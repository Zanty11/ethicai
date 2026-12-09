"""Cliente simulado de Gemini para las pruebas automáticas (sin internet)."""

import hashlib
import re

import numpy as np

DIM = 256


def _vector(texto: str) -> list[float]:
    """Embedding de juguete: bolsa de palabras con hashing."""
    v = np.zeros(DIM, dtype=np.float32)
    for palabra in re.findall(r"\w{4,}", texto.lower()):
        v[int(hashlib.md5(palabra.encode()).hexdigest(), 16) % DIM] += 1
    return v.tolist()


class ClienteSimulado:
    def __init__(self, clasificacion=None, respuesta=None):
        self.clasificacion = clasificacion or {
            "en_alcance": True, "contexto_suficiente": True,
            "preguntas_aclaracion": [], "consulta_busqueda": "",
        }
        self.respuesta = respuesta  # función (sistema, mensaje) -> str
        self.llamadas = []

    def embeddings(self, textos, tipo="RETRIEVAL_DOCUMENT"):
        return [_vector(t) for t in textos]

    def generar_json(self, sistema, mensaje, esquema):
        self.llamadas.append(("json", mensaje))
        c = dict(self.clasificacion)
        if not c.get("consulta_busqueda"):
            m = re.search(r"<consulta>\n(.*)\n</consulta>", mensaje, re.S)
            c["consulta_busqueda"] = m.group(1) if m else mensaje
        return c

    def generar(self, sistema, mensaje, temperatura=None, modelo=None):
        self.llamadas.append(("texto", mensaje))
        if self.respuesta:
            return self.respuesta(sistema, mensaje)
        # Por defecto cita la primera etiqueta del contexto y una inventada
        etiquetas = re.findall(r"^\[([^\]]+)\]", mensaje, re.M)
        cita = f"[{etiquetas[0]}]" if etiquetas else ""
        return ("**Valores y derechos en conflicto**\n- Veracidad frente a impacto visual.\n"
                f"**Lo que dicen los códigos**\nEl código pide etiquetar {cita} [FIP, art. 99].\n"
                "**Para reflexionar**\n¿Qué esperaría tu audiencia?")
