"""Proveedor externo de respaldo (API compatible con OpenAI, por defecto Groq).

ClienteGemini lo usa solo cuando Gemini no puede responder (cuotas agotadas,
servicio saturado o caído, cortes de red). Tiene los mismos métodos de
generación que ClienteGemini, pero no calcula embeddings: el índice está hecho
con gemini-embedding-001 y no se pueden mezclar vectores de modelos distintos.
"""

from __future__ import annotations

import json
import logging
import re
import time

import requests

from ethicai import config, prompts
from ethicai.llm import ErrorModelo

log = logging.getLogger("ethicai.llm")


class ClienteExterno:
    def __init__(self, api_key: str | None = None):
        self.clave = api_key or config.externo_api_key()
        if not self.clave:
            raise ErrorModelo("Falta la variable ETHICAI_EXTERNO_API_KEY.")
        self.nombre = config.EXTERNO_NOMBRE
        self.modelo = config.EXTERNO_MODELO
        self.modelo_usado = self.modelo  # puede ser el alterno (ver _enviar)
        self.url = f"{config.EXTERNO_URL}/chat/completions"

    @property
    def etiqueta(self) -> str:
        return f"{self.nombre}:{self.modelo_usado}"

    # -- Petición -----------------------------------------------------------
    def _cuerpo(self, sistema: str, mensaje: str, temperatura: float | None, **extra) -> dict:
        cuerpo = {
            "model": self.modelo,
            "messages": [{"role": "system", "content": prompts.para_respaldo(sistema)},
                         {"role": "user", "content": mensaje}],
            "temperature": config.TEMPERATURA if temperatura is None else temperatura,
            **extra,
        }
        if config.EXTERNO_RAZONAMIENTO:
            cuerpo["reasoning_effort"] = config.EXTERNO_RAZONAMIENTO
        return cuerpo

    @staticmethod
    def espera_pedida(texto: str) -> float | None:
        """Segundos que pide esperar un 429 ("Please try again in 4.8s" o "1m2.5s")."""
        m = re.search(r"try again in (?:(\d+)m)?([\d.]+)(ms|s)", texto)
        if not m:
            return None
        segundos = float(m.group(2)) / (1000 if m.group(3) == "ms" else 1)
        return int(m.group(1) or 0) * 60 + segundos

    def _enviar(self, cuerpo: dict, stream: bool = False,
                tiempo: float | None = None) -> requests.Response:
        """Envía la petición. Ante un límite por minuto (429), al generar
        espera lo que pida si es poco y reintenta una vez; si no alcanza, o al
        clasificar (con `tiempo`, que no admite esperas), prueba el modelo
        alterno, que tiene su propio límite."""
        self.modelo_usado = cuerpo["model"]
        try:
            return self._enviar_una(cuerpo, stream, tiempo)
        except ErrorModelo as e:
            if " 429 " not in f" {e} ":
                raise
            espera = self.espera_pedida(str(e))
            if tiempo is None and espera is not None and espera <= config.EXTERNO_ESPERA_LIMITE:
                log.warning("%s pide esperar %.1fs por su límite por minuto", self.etiqueta, espera)
                time.sleep(espera + 0.5)
                try:
                    return self._enviar_una(cuerpo, stream, tiempo)
                except ErrorModelo as e2:
                    if " 429 " not in f" {e2} ":
                        raise
                    e = e2
            alterno = config.EXTERNO_MODELO_ALTERNO
            if not alterno or alterno == cuerpo["model"]:
                raise e
            log.warning("%s en su límite por minuto; se usa %s", self.etiqueta, alterno)
            self.modelo_usado = alterno
            return self._enviar_una({**cuerpo, "model": alterno}, stream, tiempo)

    def _enviar_una(self, cuerpo: dict, stream: bool, tiempo: float | None) -> requests.Response:
        try:
            r = requests.post(
                self.url, json=cuerpo, stream=stream,
                headers={"Authorization": f"Bearer {self.clave}"},
                # (conexión, espera entre datos)
                timeout=(10, tiempo or config.EXTERNO_TIEMPO_MAXIMO))
        except requests.RequestException as e:
            raise ErrorModelo(f"{self.nombre}: {type(e).__name__}: {e}") from e
        if r.status_code != 200:
            detalle = r.text[:300]
            r.close()
            raise ErrorModelo(f"{self.nombre}: {r.status_code} {detalle}")
        return r

    def transcribir(self, datos: bytes, idioma: str) -> str:
        """Texto de un audio WAV con Whisper (API compatible con OpenAI)."""
        try:
            r = requests.post(
                f"{config.EXTERNO_URL}/audio/transcriptions",
                headers={"Authorization": f"Bearer {self.clave}"},
                files={"file": ("voz.wav", datos, "audio/wav")},
                data={"model": config.EXTERNO_MODELO_AUDIO, "language": idioma,
                      "response_format": "json", "temperature": "0"},
                timeout=(10, config.EXTERNO_TIEMPO_MAXIMO))
        except requests.RequestException as e:
            raise ErrorModelo(f"{self.nombre}: {type(e).__name__}: {e}") from e
        if r.status_code != 200:
            raise ErrorModelo(f"{self.nombre}: {r.status_code} {r.text[:300]}")
        return (r.json().get("text") or "").strip()

    @staticmethod
    def _texto(datos: dict) -> str:
        try:
            return datos["choices"][0]["message"]["content"] or ""
        except (KeyError, IndexError, TypeError) as e:
            raise ErrorModelo(f"Respuesta inesperada: {str(datos)[:200]}") from e

    # -- Generación ---------------------------------------------------------
    def generar(self, sistema: str, mensaje: str, temperatura: float | None = None) -> str:
        inicio = time.perf_counter()
        datos = self._enviar(self._cuerpo(sistema, mensaje, temperatura)).json()
        log.info("generar %s %.1fs", self.etiqueta, time.perf_counter() - inicio)
        return self._texto(datos).strip()

    def generar_stream(self, sistema: str, mensaje: str, temperatura: float | None = None):
        """Devuelve el texto por partes (eventos "data:" del protocolo SSE)."""
        inicio = time.perf_counter()
        # La petición se abre antes de devolver el generador: así un error de
        # cuota o de conexión salta aquí y no a mitad de la respuesta
        r = self._enviar(self._cuerpo(sistema, mensaje, temperatura, stream=True), stream=True)
        log.info("stream %s respuesta en %.1fs", self.etiqueta, time.perf_counter() - inicio)
        return self._leer_eventos(r, inicio)

    def _leer_eventos(self, r: requests.Response, inicio: float):
        # El flujo SSE llega en UTF-8 sin declararlo; requests supondría
        # ISO-8859-1 y rompería los acentos ("errÃ³neo")
        r.encoding = "utf-8"
        try:
            for linea in r.iter_lines(decode_unicode=True):
                if not linea or not linea.startswith("data:"):
                    continue
                dato = linea[5:].strip()
                if dato == "[DONE]":
                    break
                try:
                    trozo = json.loads(dato)["choices"][0]["delta"].get("content")
                except (json.JSONDecodeError, KeyError, IndexError, TypeError, AttributeError):
                    continue
                if trozo:
                    yield trozo
        except requests.RequestException as e:  # cortes a mitad de la respuesta
            raise ErrorModelo(f"{self.nombre}: {e}") from e
        finally:
            r.close()
        log.info("stream %s %.1fs", self.etiqueta, time.perf_counter() - inicio)

    def generar_json(self, sistema: str, mensaje: str, esquema: dict,
                     tiempo: float | None = None) -> dict:
        """Respuesta en modo JSON; el esquema va en las instrucciones."""
        inicio = time.perf_counter()
        sistema_json = (f"{sistema}\n\nResponde únicamente con un objeto JSON que cumpla "
                        f"este esquema:\n{json.dumps(esquema, ensure_ascii=False)}")
        datos = self._enviar(self._cuerpo(sistema_json, mensaje, 0.0,
                                          response_format={"type": "json_object"}),
                             tiempo=tiempo).json()
        log.info("clasificar %s %.1fs", self.etiqueta, time.perf_counter() - inicio)
        texto = self._texto(datos)
        try:
            resultado = json.loads(texto)
        except json.JSONDecodeError as e:
            raise ErrorModelo(f"Respuesta JSON inválida: {texto!r}") from e
        if not isinstance(resultado, dict):
            raise ErrorModelo(f"Respuesta JSON inválida: {texto!r}")
        return resultado
