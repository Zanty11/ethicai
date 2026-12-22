"""Cliente de Gemini (Google AI Studio) para embeddings y generación.

Toda la comunicación con el modelo pasa por esta clase, de modo que
las pruebas automáticas pueden reemplazarla por un cliente simulado.

Cuotas de la capa gratuita: cada modelo tiene un límite de solicitudes por
minuto y por día. Los límites por minuto se resuelven reintentando; cuando
un modelo agota su cuota DIARIA, se pasa al siguiente de
config.MODELOS_RESPALDO y se deja de usar ese modelo durante un rato.

Si ningún modelo de Gemini puede responder y hay un proveedor externo
configurado (ETHICAI_EXTERNO_API_KEY, ver externo.py), la generación pasa a él.
"""

from __future__ import annotations

import json
import re
import logging
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait

from google import genai
from google.genai import types

from ethicai import config
from ethicai import vectores as vectores_locales

PAUSA_MODELO_AGOTADO = 30 * 60  # segundos antes de volver a probar un modelo agotado
PAUSA_MODELO_LENTO = config.PAUSA_MODELO_LENTO  # ver config.py
PAUSA_MODELO_OCUPADO = 60       # segundos sin usar un modelo que llegó a su límite por minuto

# Registro de tiempos y tokens de cada llamada (se ve en la consola del servidor)
log = logging.getLogger("ethicai.llm")
if not log.handlers:
    _h = logging.StreamHandler()
    _h.setFormatter(logging.Formatter("%(asctime)s [ethicai.llm] %(message)s", "%H:%M:%S"))
    log.addHandler(_h)
    log.setLevel(logging.INFO)
    log.propagate = False


def _registrar(operacion: str, modelo: str, inicio: float, uso=None) -> None:
    tokens = ""
    if uso is not None:
        tokens = (f" entrada={getattr(uso, 'prompt_token_count', None)}"
                  f" razonamiento={getattr(uso, 'thoughts_token_count', None)}"
                  f" salida={getattr(uso, 'candidates_token_count', None)}")
    log.info("%s %s %.1fs%s", operacion, modelo, time.perf_counter() - inicio, tokens)


class ErrorModelo(RuntimeError):
    """Error al comunicarse con la API del modelo."""


class CuotaAgotada(ErrorModelo):
    """Todos los modelos disponibles agotaron su cuota diaria."""


def es_cuota_diaria(texto: str) -> bool:
    return "PerDay" in texto


def es_demora(texto: str) -> bool:
    """El modelo no respondió a tiempo (tiempo de espera del cliente o del servidor)."""
    t = texto.lower()
    return any(c in t for c in ("timed out", "timeout", "deadline_exceeded", "504"))


SENALES_TEMPORALES = (
    "429", "500", "503", "RESOURCE_EXHAUSTED", "UNAVAILABLE",
    # Cortes de red: la conexión se cayó antes de llegar a la API
    "ConnectError", "ConnectionReset", "RemoteProtocolError", "Server disconnected",
    "Connection reset", "10054", "10053",
)


def es_temporal(texto: str) -> bool:
    """Límite por minuto, servicio saturado o corte de red: se recupera en segundos."""
    return any(c in texto for c in SENALES_TEMPORALES) and not es_cuota_diaria(texto)


def _reintentar(funcion, intentos: int = 4):
    """Reintenta ante límites por minuto (429) o errores temporales."""
    espera = 2.0
    for i in range(intentos):
        try:
            return funcion()
        except Exception as e:  # la SDK lanza distintos tipos de error
            texto = f"{type(e).__name__}: {e}"  # el tipo delata los cortes de red
            # Una cuota diaria no se recupera esperando unos segundos, y si el
            # modelo se demoró es mejor pasar a otro que volver a esperarlo
            if not es_temporal(texto) or es_demora(texto) or i == intentos - 1:
                raise ErrorModelo(texto) from e
            log.warning("límite temporal (%s), reintento en %.0fs", texto[:60], espera)
            time.sleep(espera)
            espera *= 2


class ClienteGemini:
    def __init__(self, api_key: str | None = None):
        clave = api_key or config.api_key()
        if not clave:
            raise ErrorModelo("Falta la variable GEMINI_API_KEY.")
        self.cliente = genai.Client(
            api_key=clave,
            http_options=types.HttpOptions(timeout=int(config.TIEMPO_MAXIMO * 1000)))
        self.agotados: dict[str, float] = {}  # modelo -> momento en que agotó la cuota
        self.lentos: dict[str, float] = {}    # modelo -> momento en que no respondió a tiempo
        self.ocupados: dict[str, float] = {}  # modelo -> momento en que llegó al límite por minuto
        self.ultimo_modelo = config.MODELO_CHAT
        self.espera = config.TIEMPO_MAXIMO  # segundos para la llamada en curso
        self.externo = None  # proveedor externo de respaldo (opcional)
        if config.externo_api_key():
            from ethicai.externo import ClienteExterno
            self.externo = ClienteExterno()

    # -- Selección de modelo ------------------------------------------------
    def _candidatos(self, principal: str) -> list[str]:
        ahora = time.time()
        orden = [principal] + [m for m in config.MODELOS_RESPALDO if m != principal]
        con_cuota = [m for m in orden if ahora - self.agotados.get(m, 0) > PAUSA_MODELO_AGOTADO]
        libres = [m for m in con_cuota if ahora - self.lentos.get(m, 0) > PAUSA_MODELO_LENTO
                  and ahora - self.ocupados.get(m, 0) > PAUSA_MODELO_OCUPADO]
        # Si todos están en pausa por lentitud o límite por minuto, se prueban todos
        return libres or con_cuota

    def _con_respaldo(self, principal: str, llamada):
        """Ejecuta llamada(modelo) con el primer modelo que tenga cuota."""
        ultimo_error = None
        candidatos = self._candidatos(principal)
        for n, modelo in enumerate(candidatos):
            # Con proveedor externo, el último Gemini no reintenta con espera:
            # es más rápido pasar al externo
            es_ultimo = n == len(candidatos) - 1 and self.externo is None
            # Al primero se le espera menos si hay a quién pasar
            hay_otro = n < len(candidatos) - 1 or self.externo is not None
            self.espera = (min(config.TIEMPO_PRIMER_INTENTO, config.TIEMPO_MAXIMO)
                           if n == 0 and hay_otro else config.TIEMPO_MAXIMO)
            try:
                # Cada modelo tiene su propio límite por minuto: si hay otro
                # disponible, se cambia en el acto en vez de esperar a este.
                # Solo con el último candidato se reintenta con espera.
                resultado = _reintentar(lambda: llamada(modelo), intentos=4 if es_ultimo else 1)
                self.ultimo_modelo = modelo
                return resultado
            except ErrorModelo as e:
                if es_demora(str(e)):
                    log.warning("%s no respondió en %.0fs; se prueba el siguiente modelo",
                                modelo, self.espera)
                    self.lentos[modelo] = time.time()
                    ultimo_error = e
                    continue
                if es_temporal(str(e)) and not es_ultimo:
                    log.warning("%s llegó a su límite por minuto; se prueba el siguiente modelo",
                                modelo)
                    self.ocupados[modelo] = time.time()
                    ultimo_error = e
                    continue
                if not es_cuota_diaria(str(e)):
                    raise
                log.warning("%s agotó su cuota diaria; se prueba el siguiente modelo", modelo)
                self.agotados[modelo] = time.time()
                ultimo_error = e
        if ultimo_error is not None and (es_demora(str(ultimo_error))
                                         or es_temporal(str(ultimo_error))):
            raise ErrorModelo(str(ultimo_error))
        raise CuotaAgotada(str(ultimo_error or "Todos los modelos agotaron su cuota diaria."))

    def _anotar_fallo(self, modelo: str, error: ErrorModelo) -> None:
        """Deja en pausa un modelo que falló, como hace _con_respaldo."""
        texto = str(error)
        if es_demora(texto):
            self.lentos[modelo] = time.time()
        elif es_cuota_diaria(texto):
            self.agotados[modelo] = time.time()
        elif es_temporal(texto):
            self.ocupados[modelo] = time.time()

    def _con_relevo(self, abrir):
        """Como _con_respaldo(MODELO_CHAT, abrir), pero si el primer modelo no
        responde en RELEVO_SEGUNDOS se lanza el segundo en paralelo y gana el
        primero que responda. El que pierde sigue solo hasta su propio límite
        y su resultado se descarta. Si ninguno de los dos responde, sigue el
        resto de la cadena de respaldo."""
        candidatos = self._candidatos(config.MODELO_CHAT)
        if config.RELEVO_SEGUNDOS <= 0 or len(candidatos) < 2:
            return self._con_respaldo(config.MODELO_CHAT, abrir)
        principal, relevo = candidatos[:2]
        intento = lambda modelo: _reintentar(lambda: abrir(modelo), intentos=1)
        grupo = ThreadPoolExecutor(max_workers=2)
        try:
            self.espera = min(config.TIEMPO_PRIMER_INTENTO, config.TIEMPO_MAXIMO)
            modelos = {grupo.submit(intento, principal): principal}
            listos, _ = wait(modelos, timeout=config.RELEVO_SEGUNDOS)
            if not listos:
                log.warning("%s no empezó en %.0fs; se lanza %s en paralelo",
                            principal, config.RELEVO_SEGUNDOS, relevo)
                self.espera = config.TIEMPO_MAXIMO
                modelos[grupo.submit(intento, relevo)] = relevo
            pendientes = set(modelos)
            while pendientes:
                listos, pendientes = wait(pendientes, return_when=FIRST_COMPLETED)
                for futuro in listos:
                    modelo = modelos[futuro]
                    if futuro.exception() is None:
                        if modelo == relevo and pendientes:  # el principal sigue sin responder
                            self.lentos[principal] = time.time()
                        self.ultimo_modelo = modelo
                        return futuro.result()
                    log.warning("%s falló: %s", modelo, str(futuro.exception())[:100])
                    self._anotar_fallo(modelo, futuro.exception())
        finally:
            grupo.shutdown(wait=False, cancel_futures=True)
        # Los dos fallaron (y quedaron en pausa): el resto de la cadena
        return self._con_respaldo(config.MODELO_CHAT, abrir)

    def _o_externo(self, error: ErrorModelo, operacion):
        """Gemini falló: si hay proveedor externo, responde él; si no, o si
        también falla, se informa el error de Gemini."""
        if self.externo is None:
            raise error
        log.warning("Gemini no pudo responder (%s); se usa %s",
                    str(error)[:80], self.externo.etiqueta)
        try:
            resultado = operacion(self.externo)
        except ErrorModelo as e:
            log.warning("%s tampoco pudo responder: %s", self.externo.etiqueta, str(e)[:120])
            raise error from e
        self.ultimo_modelo = self.externo.etiqueta
        return resultado

    def _config(self, sistema: str, temperatura: float | None, **extra):
        razonamiento = None
        if config.NIVEL_RAZONAMIENTO:
            razonamiento = types.ThinkingConfig(thinking_level=config.NIVEL_RAZONAMIENTO)
        return types.GenerateContentConfig(
            system_instruction=sistema,
            temperature=config.TEMPERATURA if temperatura is None else temperatura,
            thinking_config=razonamiento,
            http_options=types.HttpOptions(
                timeout=int(max(self.espera, config.ESPERA_MINIMA_GEMINI) * 1000)),
            **extra,
        )

    # -- Embeddings ---------------------------------------------------------
    def embeddings(self, textos: list[str], tipo: str = "RETRIEVAL_DOCUMENT") -> list[list[float]]:
        """Convierte textos en vectores. tipo: RETRIEVAL_DOCUMENT o RETRIEVAL_QUERY."""
        if vectores_locales.es_local(config.MODELO_EMBEDDINGS):
            inicio = time.perf_counter()
            resultado = vectores_locales.embeddings(textos, tipo, config.MODELO_EMBEDDINGS)
            _registrar(f"embeddings({len(textos)})", config.MODELO_EMBEDDINGS, inicio)
            return resultado
        vectores: list[list[float]] = []
        inicio = time.perf_counter()
        for i in range(0, len(textos), 50):  # lotes de 50 textos
            lote = textos[i:i + 50]
            # Al construir el índice se envían muchos textos seguidos y la capa
            # gratuita limita los embeddings por minuto: si la API pide esperar
            # (retryDelay), se espera lo indicado en vez de rendirse.
            for intento in range(6):
                try:
                    r = _reintentar(lambda: self.cliente.models.embed_content(
                        model=config.MODELO_EMBEDDINGS,
                        contents=lote,
                        config=types.EmbedContentConfig(task_type=tipo),
                    ))
                    break
                except ErrorModelo as e:
                    texto = str(e)
                    if "429" not in texto or es_cuota_diaria(texto) or intento == 5:
                        raise
                    m = re.search(r"retryDelay['\"]?\s*:\s*['\"]?(\d+)", texto)
                    espera = int(m.group(1)) + 2 if m else 30
                    log.warning("límite de embeddings por minuto; se espera %ss (lote %d)",
                                espera, i // 50 + 1)
                    time.sleep(espera)
            vectores.extend(e.values for e in r.embeddings)
        _registrar(f"embeddings({len(textos)})", config.MODELO_EMBEDDINGS, inicio)
        return vectores

    # -- Generación ---------------------------------------------------------
    def generar(self, sistema: str, mensaje: str, temperatura: float | None = None,
                modelo: str | None = None) -> str:
        """modelo: el primero que se prueba (por defecto MODELO_CHAT); para tareas
        sencillas como traducir basta uno ligero."""
        inicio = time.perf_counter()
        try:
            r = self._con_respaldo(modelo or config.MODELO_CHAT, lambda modelo: self.cliente.models.generate_content(
                model=modelo, contents=mensaje, config=self._config(sistema, temperatura)))
        except ErrorModelo as e:
            return self._o_externo(e, lambda ext: ext.generar(sistema, mensaje, temperatura))
        _registrar("generar", self.ultimo_modelo, inicio, getattr(r, "usage_metadata", None))
        return (r.text or "").strip()

    def transcribir(self, sistema: str, mensaje: str, datos: bytes, idioma: str) -> str:
        """Texto de un mensaje de voz (WAV). Primero el proveedor externo
        (Whisper, sin gastar cuota de Gemini); si falla o no hay, Gemini."""
        if self.externo is not None:
            inicio = time.perf_counter()
            try:
                texto = self.externo.transcribir(datos, idioma)
                _registrar("voz", config.EXTERNO_MODELO_AUDIO, inicio)
                return texto
            except ErrorModelo as e:
                log.warning("%s no pudo transcribir (%s); transcribe Gemini",
                            self.externo.etiqueta, str(e)[:120])
        inicio = time.perf_counter()
        partes = [types.Part.from_bytes(data=datos, mime_type="audio/wav"), mensaje]
        r = self._con_respaldo(config.MODELO_CLASIFICADOR, lambda modelo: self.cliente.models.generate_content(
            model=modelo, contents=partes, config=self._config(sistema, 0.0)))
        _registrar("voz", self.ultimo_modelo, inicio, getattr(r, "usage_metadata", None))
        return (r.text or "").strip()

    def describir_imagen(self, sistema: str, mensaje: str, datos: bytes, mime: str) -> str:
        """Describe una imagen adjunta. Solo Gemini ve imágenes: si no puede
        responder, el error llega al usuario (el proveedor externo no sirve)."""
        inicio = time.perf_counter()
        partes = [types.Part.from_bytes(data=datos, mime_type=mime), mensaje]
        r = self._con_respaldo(config.MODELO_CHAT, lambda modelo: self.cliente.models.generate_content(
            model=modelo, contents=partes, config=self._config(sistema, 0.2)))
        _registrar("imagen", self.ultimo_modelo, inicio, getattr(r, "usage_metadata", None))
        return (r.text or "").strip()

    def generar_stream(self, sistema: str, mensaje: str, temperatura: float | None = None):
        """Como generar(), pero devuelve el texto por partes a medida que llega."""

        def abrir(modelo):
            # El error de cuota llega al pedir el primer trozo, así que se lee
            # aquí para que _con_respaldo pueda cambiar de modelo.
            flujo = iter(self.cliente.models.generate_content_stream(
                model=modelo, contents=mensaje, config=self._config(sistema, temperatura)))
            return flujo, next(flujo, None)

        inicio = time.perf_counter()
        try:
            flujo, primero = self._con_relevo(abrir)
        except ErrorModelo as e:
            yield from self._o_externo(e, lambda ext: ext.generar_stream(sistema, mensaje, temperatura))
            return
        log.info("stream %s primer trozo en %.1fs", self.ultimo_modelo, time.perf_counter() - inicio)
        uso = getattr(primero, "usage_metadata", None)
        try:
            if primero is not None and primero.text:
                yield primero.text
            for parte in flujo:
                uso = getattr(parte, "usage_metadata", None) or uso
                if parte.text:
                    yield parte.text
        except Exception as e:  # cortes a mitad de la respuesta
            raise ErrorModelo(str(e)) from e
        _registrar("stream", self.ultimo_modelo, inicio, uso)

    def generar_json(self, sistema: str, mensaje: str, esquema: dict) -> dict:
        """Genera una respuesta estructurada que cumple el esquema JSON dado.

        Con proveedor externo, clasifica primero él (config.CLASIFICAR_CON_EXTERNO):
        así cada mensaje gasta una sola llamada de Gemini, la de la respuesta.
        Si el externo falla o tarda, clasifica Gemini."""
        if self.externo is not None and config.CLASIFICAR_CON_EXTERNO:
            try:
                resultado = self.externo.generar_json(sistema, mensaje, esquema,
                                                      tiempo=config.EXTERNO_TIEMPO_CLASIFICAR)
                self.ultimo_modelo = self.externo.etiqueta
                return resultado
            except ErrorModelo as e:
                log.warning("%s no pudo clasificar (%s); clasifica Gemini",
                            self.externo.etiqueta, str(e)[:120])
            return self._json_gemini(sistema, mensaje, esquema)
        try:
            return self._json_gemini(sistema, mensaje, esquema)
        except ErrorModelo as e:
            return self._o_externo(e, lambda ext: ext.generar_json(sistema, mensaje, esquema))

    def _json_gemini(self, sistema: str, mensaje: str, esquema: dict) -> dict:
        inicio = time.perf_counter()
        r = self._con_respaldo(config.MODELO_CLASIFICADOR, lambda modelo: self.cliente.models.generate_content(
            model=modelo, contents=mensaje,
            config=self._config(sistema, 0.0, response_mime_type="application/json",
                                response_json_schema=esquema)))
        _registrar("clasificar", self.ultimo_modelo, inicio, getattr(r, "usage_metadata", None))
        try:
            return json.loads(r.text)
        except (json.JSONDecodeError, TypeError) as e:
            raise ErrorModelo(f"Respuesta JSON inválida: {r.text!r}") from e
