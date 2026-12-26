"""Orquestación del diálogo: implementa el flujo conversacional de EthicAI.

Flujo por mensaje:
  1. Clasificación (salida JSON): charla, seguimiento, caso, consulta o
     fuera de alcance.
  2. Fuera de alcance -> explica el alcance y da ejemplos.
  3. Charla (saludos, agradecimientos, preguntas sobre EthicAI) -> respuesta
     conversacional breve, sin búsqueda ni citas.
  4. Caso nuevo demasiado vago -> pide aclaración (una sola vez por caso).
  5. Recuperación de fragmentos en la base de conocimiento.
  6. Caso nuevo -> análisis en cuatro partes con citas verificadas (o, sin
     respaldo documental, principios generales sin citar).
  7. Seguimiento o consulta -> respuesta conversacional que mantiene el hilo
     del caso actual y cita solo si hay fragmentos con respaldo.
  8. Opcional: profundizar desde otra perspectiva ética.

Las respuestas se pueden recibir por partes (streaming) pasando una función
`al_escribir(texto_acumulado)` a procesar() o profundizar().
"""

from __future__ import annotations

import logging
import re
import threading
from collections import OrderedDict
from dataclasses import dataclass, field, replace
from itertools import zip_longest
from typing import Callable

from ethicai import config, prompts
from ethicai.estilo import esperar_al_escribir, sin_relleno
from ethicai.citas import suavizar, verificar
from ethicai.i18n import normalizar, t
from ethicai.indice import Indice, Resultado
from ethicai.llm import ErrorModelo

log = logging.getLogger("ethicai.orquestador")

Escritor = Callable[[str], None] | None


@dataclass
class Respuesta:
    # fuera_alcance | charla | aclaracion | sin_respaldo | analisis | conversacion
    tipo: str
    texto: str
    fragmentos: list[Resultado] = field(default_factory=list)
    citas_eliminadas: list[str] = field(default_factory=list)
    consulta_busqueda: str = ""
    caso: str = ""                 # caso completo analizado (para profundizar)


def formatear_historial(historial: list[dict], n: int = config.TURNOS_HISTORIAL) -> str:
    lineas = []
    for m in historial[-n:]:
        rol = "Usuario" if m["role"] == "user" else "EthicAI"
        lineas.append(f"{rol}: {m['content'][:1200]}")
    return "\n".join(lineas)


def formatear_contexto(resultados: list[Resultado], indice: Indice | None = None) -> str:
    """Fragmentos para el modelo, cada uno con su etiqueta y de qué fuente es
    (tipo de documento, ámbito, tipo de medio y organismo), para que pueda
    situarla."""
    bloques = []
    for r in resultados:
        f = r.fragmento
        ficha = indice.ficha(f) if indice is not None else {}
        datos = " · ".join(str(ficha[c]) for c in ("tipo", "ambito", "medio", "organismo") if ficha.get(c))
        cabecera = f"[{f.etiqueta}] ({f.documento}" + (f" — {datos}" if datos else "") + ")"
        bloques.append(f"{cabecera}\n{f.texto}")
    return "\n\n".join(bloques)


# Menos que config.TOP_K: así queda al menos un puesto para lo que encuentre la
# búsqueda por su cuenta, aunque el clasificador nombre todos los que puede
MAX_APARTADOS = 5


def _apartado_exacto(apartado: str) -> str:
    """Lo que escribe el clasificador, con la forma de las etiquetas: ni "LGPD
    (Brasil) artículo 14" ni "Ley 1581 de Colombia artículo 7" ni "FIP 7"
    coincidirían con "LGPD, art. 14", "Ley 1581, art. 7" y "FIP, art. 7"."""
    texto = re.sub(r"^(FIP|FENAJ|UNESCO|LGPD|Ley [\d.]+)\b.*?\s(art|párr)", r"\1 \2", apartado.strip())
    return re.sub(r"^(FIP|FENAJ|LGPD|Ley [\d.]+) (\d+)$", r"\1 artículo \2", texto)


def apartados_de_temas(temas) -> list[str]:
    """Normas de los temas elegidos (prompts.TEMAS), alternando entre ellos
    para que el segundo tema también tenga lugar."""
    listas = [prompts.TEMAS[t][1] for t in dict.fromkeys(t for t in temas or [] if isinstance(t, str))
              if t in prompts.TEMAS][:2]
    mezcla = [a for fila in zip_longest(*listas) for a in fila if a]
    return list(dict.fromkeys(mezcla))


def leyes_de_paises(consulta: str, temas) -> list[str]:
    """Leyes de datos de los países que nombra la consulta, alternando entre
    ellos: "Argentina, Brasil y Colombia" trae primero una de cada uno."""
    if not prompts.TEMAS_DE_DATOS & {t for t in temas or [] if isinstance(t, str)}:
        return []
    texto = consulta.lower().replace("brazil", "brasil")
    listas = [leyes for pais, leyes in prompts.LEYES_DE_DATOS.items() if pais in texto]
    return [a for fila in zip_longest(*listas) for a in fila if a]


def con_apartados(consulta_busqueda: str, apartados, temas=None) -> str:
    """Agrega a la búsqueda los apartados que nombró el clasificador ("Guía
    ADEPA principio 04") y los de los temas que eligió: la búsqueda híbrida
    los pone delante y el redactor los recibe en <normas_del_tema>."""
    nombrados = [_apartado_exacto(a) for a in apartados or [] if isinstance(a, str)]
    # La ley de cada país nombrado va primero: el clasificador podía llenar los
    # puestos con Argentina y Brasil y dejar fuera a Colombia
    paises = leyes_de_paises(consulta_busqueda, temas)[:3]
    nuevos = [a for a in dict.fromkeys(paises + nombrados + apartados_de_temas(temas))
              if a and a.lower() not in consulta_busqueda.lower()][:MAX_APARTADOS]
    return "; ".join([consulta_busqueda, *nuevos]) if nuevos else consulta_busqueda


def normas_senaladas(resultados: list[Resultado]) -> list[str]:
    return [r.fragmento.etiqueta for r in resultados if r.senalado]


class Asistente:
    def __init__(self, cliente, indice: Indice,
                 top_k: int | None = None, umbral: float | None = None):
        self.cliente = cliente
        self.indice = indice
        self.top_k = config.TOP_K if top_k is None else top_k
        self.umbral = config.UMBRAL_SIMILITUD if umbral is None else umbral
        # Pregunta repetida al inicio de una conversación -> respuesta guardada
        self.memoria: OrderedDict[tuple[str, str], Respuesta] = OrderedDict()
        self._candado = threading.Lock()

    # -- Generación (con streaming opcional) ------------------------------
    def _generar(self, sistema: str, mensaje: str, al_escribir: Escritor = None) -> str:
        """Genera la respuesta sin arranques de relleno ("Es una pregunta
        excelente."): se quitan también mientras se escribe en vivo."""
        if al_escribir is None or not hasattr(self.cliente, "generar_stream"):
            texto = sin_relleno(self.cliente.generar(sistema, mensaje))
            if al_escribir:
                al_escribir(texto)
            return texto
        texto = mostrado = ""
        for parte in self.cliente.generar_stream(sistema, mensaje):
            texto += parte
            if not esperar_al_escribir(texto):
                mostrado = sin_relleno(texto)
                al_escribir(mostrado)
        texto = sin_relleno(texto.strip())
        if texto != mostrado.strip():
            al_escribir(texto)
        return texto

    # -- Paso 1: clasificación --------------------------------------------
    def clasificar(self, consulta: str, historial: list[dict], idioma: str = "es") -> dict:
        r = self.cliente.generar_json(
            prompts.sistema_clasificador(idioma),
            prompts.mensaje_clasificador(consulta, formatear_historial(historial)),
            prompts.ESQUEMA_CLASIFICADOR,
        )
        en_alcance = bool(r.get("en_alcance", True))
        tipo = r.get("tipo")
        if tipo not in prompts.TIPOS_CONSULTA:  # respuesta antigua o incompleta
            tipo = "caso" if en_alcance else "fuera_alcance"
        if tipo == "fuera_alcance":
            en_alcance = False
        return {
            "tipo": tipo,
            "en_alcance": en_alcance,
            "contexto_suficiente": bool(r.get("contexto_suficiente", True)),
            "preguntas_aclaracion": list(r.get("preguntas_aclaracion") or [])[:3],
            "consulta_busqueda": con_apartados((r.get("consulta_busqueda") or consulta).strip(),
                                               r.get("apartados"), r.get("temas")),
        }

    # -- Recuperación -----------------------------------------------------
    def recuperar(self, consulta_busqueda: str) -> list[Resultado]:
        vector = self.cliente.embeddings([consulta_busqueda], "RETRIEVAL_QUERY")[0]
        return self.indice.buscar(vector, self.top_k,
                                  max_por_documento=config.MAX_POR_DOCUMENTO,
                                  margen=config.MARGEN_DIVERSIDAD,
                                  consulta=consulta_busqueda)

    def hay_respaldo(self, resultados: list[Resultado]) -> bool:
        # En la búsqueda híbrida el primero no es siempre el más parecido
        return bool(resultados) and max(r.similitud for r in resultados) >= self.umbral

    # -- Análisis completo ------------------------------------------------
    def analizar(self, caso: str, resultados: list[Resultado], historial: list[dict],
                 perspectiva: str = "", idioma: str = "es",
                 al_escribir: Escritor = None) -> tuple[str, list[str]]:
        texto = self._generar(
            prompts.sistema_tutor(idioma),
            prompts.mensaje_tutor(caso, formatear_contexto(resultados, self.indice),
                                  formatear_historial(historial), perspectiva,
                                  normas_senaladas(resultados)),
            al_escribir,
        )
        etiquetas = [r.fragmento.etiqueta for r in resultados]
        return verificar(suavizar(texto) if normalizar(idioma) == "es" else texto, etiquetas)

    # -- Respuesta conversacional -----------------------------------------
    def conversar(self, consulta: str, resultados: list[Resultado], historial: list[dict],
                  caso_actual: str = "", idioma: str = "es",
                  al_escribir: Escritor = None) -> tuple[str, list[str]]:
        texto = self._generar(
            prompts.sistema_conversacion(idioma),
            prompts.mensaje_conversacion(consulta, formatear_contexto(resultados, self.indice),
                                         formatear_historial(historial), caso_actual,
                                         normas_senaladas(resultados)),
            al_escribir,
        )
        etiquetas = [r.fragmento.etiqueta for r in resultados]
        return verificar(suavizar(texto) if normalizar(idioma) == "es" else texto, etiquetas)

    def transcribir(self, datos: bytes, idioma: str = "es") -> str:
        """Texto de un mensaje de voz; vacío si no se oye nada."""
        idioma = normalizar(idioma)
        texto = self.cliente.transcribir(prompts.sistema_transcripcion(idioma),
                                         t("voz_pedido", idioma), datos, idioma)
        return "" if texto.strip(" .") in {"", "(sin voz)"} else texto

    def describir_imagen(self, datos: bytes, mime: str, idioma: str = "es") -> str:
        """Descripción objetiva de una foto adjunta, que entra al caso como texto."""
        texto = self.cliente.describir_imagen(prompts.sistema_imagen(idioma),
                                              t("imagen_pedido", idioma), datos, mime)
        if not texto:
            raise ErrorModelo("descripción de imagen vacía")
        return texto

    # -- Flujo completo ----------------------------------------------------
    def procesar(self, consulta: str, historial: list[dict],
                 caso_pendiente: str | None = None, idioma: str = "es",
                 caso_actual: str | None = None, al_escribir: Escritor = None) -> Respuesta:
        """Procesa un mensaje del usuario.

        caso_pendiente: caso al que el usuario responde si en el turno
            anterior se le pidió una aclaración.
        caso_actual: último caso analizado, para entender seguimientos.
        idioma: es | en | pt, idioma de la respuesta.
        al_escribir: función que recibe el texto acumulado mientras se genera.

        Una pregunta que ya se respondió, al inicio de una conversación y en
        el mismo idioma, se responde desde la memoria sin llamar al modelo:
        sin historial la respuesta depende solo de la pregunta.
        """
        clave = None
        if config.MEMORIA_RESPUESTAS > 0 and not historial and not caso_pendiente and not caso_actual:
            clave = (idioma, " ".join(consulta.lower().split()))
            with self._candado:
                guardada = self.memoria.get(clave)
                if guardada is not None:
                    self.memoria.move_to_end(clave)
            if guardada is not None:
                log.info("pregunta repetida: respuesta guardada, sin llamadas al modelo")
                if al_escribir:
                    al_escribir(guardada.texto)
                return replace(guardada, fragmentos=list(guardada.fragmentos),
                               citas_eliminadas=list(guardada.citas_eliminadas))
        respuesta = self._procesar(consulta, historial, caso_pendiente, idioma,
                                   caso_actual, al_escribir)
        if clave is not None and respuesta.texto.strip():
            with self._candado:
                self.memoria[clave] = respuesta
                while len(self.memoria) > config.MEMORIA_RESPUESTAS:
                    self.memoria.popitem(last=False)
        return respuesta

    def _procesar(self, consulta: str, historial: list[dict], caso_pendiente: str | None,
                  idioma: str, caso_actual: str | None, al_escribir: Escritor) -> Respuesta:
        caso = (f"{caso_pendiente}\n{t('aclaracion_usuario', idioma)}: {consulta}"
                if caso_pendiente else consulta)

        clasif = self.clasificar(caso, historial, idioma)
        tipo = clasif["tipo"]
        if caso_pendiente and tipo not in ("fuera_alcance", "charla"):
            tipo = "caso"  # el usuario está completando el caso que se le pidió

        if tipo == "fuera_alcance":
            return Respuesta("fuera_alcance", t("fuera_alcance", idioma))

        if tipo == "charla":
            texto, eliminadas = self.conversar(consulta, [], historial, caso_actual or "",
                                               idioma, al_escribir)
            return Respuesta("charla", texto, citas_eliminadas=eliminadas)

        # Solo se pide aclaración una vez por caso, para no entrar en bucle
        if tipo == "caso" and not clasif["contexto_suficiente"] and caso_pendiente is None:
            preguntas = clasif["preguntas_aclaracion"] or t("aclaracion_defecto", idioma)
            texto = (t("aclaracion_intro", idioma) + "\n\n"
                     + "\n".join(f"- {p}" for p in preguntas))
            return Respuesta("aclaracion", texto, caso=caso)

        resultados = self.recuperar(clasif["consulta_busqueda"])
        respaldo = self.hay_respaldo(resultados)

        if tipo == "caso":
            if not respaldo:
                texto = self._generar(prompts.sistema_sin_respaldo(idioma),
                                      f"<consulta>\n{caso}\n</consulta>", al_escribir)
                # Por seguridad, se eliminan citas aunque el modelo las agregue
                texto, eliminadas = verificar(texto, [])
                return Respuesta("sin_respaldo", texto, resultados, eliminadas,
                                 clasif["consulta_busqueda"], caso)
            texto, eliminadas = self.analizar(caso, resultados, historial, idioma=idioma,
                                              al_escribir=al_escribir)
            return Respuesta("analisis", texto, resultados, eliminadas,
                             clasif["consulta_busqueda"], caso)

        # Seguimiento o consulta conceptual: respuesta libre que mantiene el hilo
        usados = resultados if respaldo else []
        texto, eliminadas = self.conversar(consulta, usados, historial, caso_actual or "",
                                           idioma, al_escribir)
        return Respuesta("conversacion", texto, usados, eliminadas,
                         clasif["consulta_busqueda"], caso_actual or "")

    def profundizar(self, clave_perspectiva: str, anterior: Respuesta,
                    historial: list[dict], idioma: str = "es",
                    al_escribir: Escritor = None) -> Respuesta:
        """Repite el análisis del último caso desde otra corriente ética."""
        nombre, instruccion = prompts.perspectivas(idioma)[clave_perspectiva]
        encabezado = f"#### {nombre}\n\n"
        escribir = (lambda txt: al_escribir(encabezado + txt)) if al_escribir else None
        texto, eliminadas = self.analizar(anterior.caso, anterior.fragmentos,
                                          historial, perspectiva=instruccion, idioma=idioma,
                                          al_escribir=escribir)
        return Respuesta("analisis", encabezado + texto, anterior.fragmentos,
                         eliminadas, anterior.consulta_busqueda, anterior.caso)
