"""Historial de conversaciones: conversión a JSON y de vuelta.

Las conversaciones se guardan en el navegador del usuario (localStorage),
así cada persona ve solo las suyas y no se almacena nada en el servidor.
Este módulo no depende de Streamlit para poder probarlo sin interfaz.

Formato de una conversación:
    {"id": str, "titulo": str, "fecha": "AAAA-MM-DDTHH:MM:SS",
     "mensajes": [...], "ultima": {...} | None, "caso_pendiente": str | None}

Los fragmentos citados se guardan solo por id y similitud; al restaurar se
recuperan del índice actual (si un PDF cambió, los que ya no existen se omiten).
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime

from ethicai.i18n import t
from ethicai.indice import Resultado
from ethicai.orquestador import Respuesta

MAX_CONVERSACIONES = 30
LARGO_TITULO = 48


def nuevo_id() -> str:
    return uuid.uuid4().hex[:10]


def ahora() -> str:
    return datetime.now().isoformat(timespec="seconds")


# -- Fragmentos -----------------------------------------------------------

def _fragmentos_a_lista(resultados) -> list[dict]:
    return [{"id": r.fragmento.id, "similitud": round(float(r.similitud), 4)} for r in resultados]


def _fragmentos_desde_lista(lista, indice) -> list[Resultado]:
    por_id = {f.id: f for f in indice.fragmentos}
    return [Resultado(por_id[d["id"]], float(d.get("similitud", 0.0)))
            for d in lista or [] if isinstance(d, dict) and d.get("id") in por_id]


# -- Mensajes y respuestas ------------------------------------------------

def serializar_mensaje(m: dict) -> dict:
    s = {k: v for k, v in m.items() if k != "fragmentos"}
    if m.get("fragmentos"):
        s["fragmentos"] = _fragmentos_a_lista(m["fragmentos"])
    return s


def restaurar_mensaje(m: dict, indice) -> dict:
    r = dict(m)
    if m.get("fragmentos"):
        r["fragmentos"] = _fragmentos_desde_lista(m["fragmentos"], indice)
    return r


def serializar_respuesta(r: Respuesta | None) -> dict | None:
    if r is None:
        return None
    return {"tipo": r.tipo, "texto": r.texto, "caso": r.caso,
            "consulta_busqueda": r.consulta_busqueda,
            "fragmentos": _fragmentos_a_lista(r.fragmentos)}


def restaurar_respuesta(d: dict | None, indice) -> Respuesta | None:
    if not d:
        return None
    return Respuesta(d.get("tipo", "analisis"), d.get("texto", ""),
                     _fragmentos_desde_lista(d.get("fragmentos"), indice),
                     consulta_busqueda=d.get("consulta_busqueda", ""), caso=d.get("caso", ""))


# -- Conversaciones -------------------------------------------------------

def tiene_contenido(mensajes: list[dict]) -> bool:
    """Una conversación se guarda solo si el usuario llegó a escribir algo."""
    return any(m.get("role") == "user" for m in mensajes)


def titulo(mensajes: list[dict], idioma: str) -> str:
    """Primer mensaje escrito por el usuario (o la opción elegida), acortado."""
    for m in mensajes:
        if m.get("role") == "user" and m.get("content"):
            texto = " ".join(m["content"].split())
            return texto if len(texto) <= LARGO_TITULO else texto[:LARGO_TITULO - 1].rstrip() + "…"
    for m in mensajes:
        if m.get("role") == "user" and m.get("i18n", [None])[0] == "opciones":
            return t("opciones", idioma)[m["i18n"][1]]
    return t("conversacion_sin_titulo", idioma)


def empaquetar(conv_id: str, mensajes: list[dict], ultima, caso_pendiente,
               idioma: str, fecha: str | None = None) -> dict:
    return {
        "id": conv_id,
        "titulo": titulo(mensajes, idioma),
        "fecha": fecha or ahora(),
        "mensajes": [serializar_mensaje(m) for m in mensajes],
        "ultima": serializar_respuesta(ultima),
        "caso_pendiente": caso_pendiente,
    }


def ordenar(conversaciones: dict[str, dict]) -> list[dict]:
    """Más recientes primero."""
    return sorted(conversaciones.values(), key=lambda c: c.get("fecha", ""), reverse=True)


def a_json(conversaciones: dict[str, dict]) -> str:
    recientes = ordenar(conversaciones)[:MAX_CONVERSACIONES]
    return json.dumps(recientes, ensure_ascii=False, separators=(",", ":"))


def fusionar(locales: dict[str, dict], texto_guardado: str | None,
             propias: set[str], borrados: set[str]) -> dict[str, dict]:
    """Une lo guardado en el navegador con lo que tiene esta sesión.

    Varias pestañas comparten el mismo localStorage. Cada una solo es dueña
    de las conversaciones que tocó (`propias`) y de las que borró
    (`borrados`); del resto manda lo guardado, así lo que se hizo en otra
    pestaña aparece aquí en lugar de perderse.
    """
    guardadas = desde_json(texto_guardado)
    resultado: dict[str, dict] = {}
    for cid, c in guardadas.items():
        if cid in borrados:
            continue
        local = locales.get(cid)
        if local and cid in propias and local.get("fecha", "") >= c.get("fecha", ""):
            resultado[cid] = local
        else:
            resultado[cid] = c
    # Conversaciones de esta sesión que aún no llegaron a guardarse
    for cid in propias:
        if cid in locales and cid not in resultado and cid not in borrados:
            resultado[cid] = locales[cid]
    return resultado


def desde_json(texto: str | None) -> dict[str, dict]:
    """Lee el historial guardado; si está vacío o dañado, devuelve {}."""
    if not texto:
        return {}
    try:
        datos = json.loads(texto)
    except (json.JSONDecodeError, TypeError):
        return {}
    if not isinstance(datos, list):
        return {}
    return {c["id"]: c for c in datos
            if isinstance(c, dict) and isinstance(c.get("id"), str)
            and isinstance(c.get("mensajes"), list)}
