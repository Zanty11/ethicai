"""Cliente de Gemini (Google AI Studio) para embeddings y generación.

Toda la comunicación con el modelo pasa por esta clase, de modo que
las pruebas automáticas pueden reemplazarla por un cliente simulado.

Cuotas de la capa gratuita: cada modelo tiene un límite de solicitudes por
minuto y por día. Los límites por minuto se resuelven reintentando; cuando
un modelo agota su cuota DIARIA, se pasa al siguiente de
config.MODELOS_RESPALDO y se deja de usar ese modelo durante un rato.
"""

from __future__ import annotations

import json
import time

from google import genai
from google.genai import types

from ethicai import config

PAUSA_MODELO_AGOTADO = 30 * 60  # segundos antes de volver a probar un modelo agotado


class ErrorModelo(RuntimeError):
    """Error al comunicarse con la API del modelo."""


class CuotaAgotada(ErrorModelo):
    """Todos los modelos disponibles agotaron su cuota diaria."""


def es_cuota_diaria(texto: str) -> bool:
    return "PerDay" in texto


def _reintentar(funcion, intentos: int = 4):
    """Reintenta ante límites por minuto (429) o errores temporales."""
    espera = 2.0
    for i in range(intentos):
        try:
            return funcion()
        except Exception as e:  # la SDK lanza distintos tipos de error
            texto = str(e)
            temporal = any(c in texto for c in ("429", "500", "503", "RESOURCE_EXHAUSTED", "UNAVAILABLE"))
            # Una cuota diaria no se recupera esperando unos segundos
            if not temporal or es_cuota_diaria(texto) or i == intentos - 1:
                raise ErrorModelo(texto) from e
            time.sleep(espera)
            espera *= 2


class ClienteGemini:
    def __init__(self, api_key: str | None = None):
        clave = api_key or config.api_key()
        if not clave:
            raise ErrorModelo("Falta la variable GEMINI_API_KEY.")
        self.cliente = genai.Client(api_key=clave)
        self.agotados: dict[str, float] = {}  # modelo -> momento en que agotó la cuota
        self.ultimo_modelo = config.MODELO_CHAT

    # -- Selección de modelo ------------------------------------------------
    def _candidatos(self, principal: str) -> list[str]:
        ahora = time.time()
        orden = [principal] + [m for m in config.MODELOS_RESPALDO if m != principal]
        libres = [m for m in orden if ahora - self.agotados.get(m, 0) > PAUSA_MODELO_AGOTADO]
        return libres

    def _con_respaldo(self, principal: str, llamada):
        """Ejecuta llamada(modelo) con el primer modelo que tenga cuota."""
        ultimo_error = None
        for modelo in self._candidatos(principal):
            try:
                resultado = _reintentar(lambda: llamada(modelo))
                self.ultimo_modelo = modelo
                return resultado
            except ErrorModelo as e:
                if not es_cuota_diaria(str(e)):
                    raise
                self.agotados[modelo] = time.time()
                ultimo_error = e
        raise CuotaAgotada(str(ultimo_error or "Todos los modelos agotaron su cuota diaria."))

    def _config(self, sistema: str, temperatura: float | None, **extra):
        return types.GenerateContentConfig(
            system_instruction=sistema,
            temperature=config.TEMPERATURA if temperatura is None else temperatura,
            **extra,
        )

    # -- Embeddings ---------------------------------------------------------
    def embeddings(self, textos: list[str], tipo: str = "RETRIEVAL_DOCUMENT") -> list[list[float]]:
        """Convierte textos en vectores. tipo: RETRIEVAL_DOCUMENT o RETRIEVAL_QUERY."""
        vectores: list[list[float]] = []
        for i in range(0, len(textos), 50):  # lotes de 50 textos
            lote = textos[i:i + 50]
            r = _reintentar(lambda: self.cliente.models.embed_content(
                model=config.MODELO_EMBEDDINGS,
                contents=lote,
                config=types.EmbedContentConfig(task_type=tipo),
            ))
            vectores.extend(e.values for e in r.embeddings)
        return vectores

    # -- Generación ---------------------------------------------------------
    def generar(self, sistema: str, mensaje: str, temperatura: float | None = None) -> str:
        r = self._con_respaldo(config.MODELO_CHAT, lambda modelo: self.cliente.models.generate_content(
            model=modelo, contents=mensaje, config=self._config(sistema, temperatura)))
        return (r.text or "").strip()

    def generar_stream(self, sistema: str, mensaje: str, temperatura: float | None = None):
        """Como generar(), pero devuelve el texto por partes a medida que llega."""

        def abrir(modelo):
            # El error de cuota llega al pedir el primer trozo, así que se lee
            # aquí para que _con_respaldo pueda cambiar de modelo.
            flujo = iter(self.cliente.models.generate_content_stream(
                model=modelo, contents=mensaje, config=self._config(sistema, temperatura)))
            return flujo, next(flujo, None)

        flujo, primero = self._con_respaldo(config.MODELO_CHAT, abrir)
        try:
            if primero is not None and primero.text:
                yield primero.text
            for parte in flujo:
                if parte.text:
                    yield parte.text
        except Exception as e:  # cortes a mitad de la respuesta
            raise ErrorModelo(str(e)) from e

    def generar_json(self, sistema: str, mensaje: str, esquema: dict) -> dict:
        """Genera una respuesta estructurada que cumple el esquema JSON dado."""
        r = self._con_respaldo(config.MODELO_CLASIFICADOR, lambda modelo: self.cliente.models.generate_content(
            model=modelo, contents=mensaje,
            config=self._config(sistema, 0.0, response_mime_type="application/json",
                                response_json_schema=esquema)))
        try:
            return json.loads(r.text)
        except (json.JSONDecodeError, TypeError) as e:
            raise ErrorModelo(f"Respuesta JSON inválida: {r.text!r}") from e
