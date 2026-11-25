"""Verificación de citas.

Después de generar una respuesta, se comprueba que cada cita entre
corchetes corresponda a un fragmento efectivamente recuperado. Las
citas que no coinciden se eliminan y se informa al usuario. Es un
control contra referencias inventadas, el tipo de alucinación que
RAGTruth muestra que persiste incluso con recuperación documental.
"""

from __future__ import annotations

import re
import unicodedata

PATRON_CITA = re.compile(r"\[([^\[\]\n]{3,80})\]")


def _normalizar(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", texto)
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", texto.lower()).strip(" .")


def parece_cita(contenido: str) -> bool:
    """True si el texto entre corchetes tiene forma de cita a un código."""
    return bool(re.match(r"\s*(fip|spj|unesco)\b", contenido, flags=re.I))


def verificar(respuesta: str, etiquetas_validas: list[str]) -> tuple[str, list[str]]:
    """Elimina las citas que no corresponden a fragmentos recuperados.

    Devuelve la respuesta corregida y la lista de citas eliminadas.
    """
    validas = {_normalizar(e) for e in etiquetas_validas}
    eliminadas: list[str] = []

    def reemplazar(m: re.Match) -> str:
        contenido = m.group(1)
        if not parece_cita(contenido):
            return m.group(0)  # no es una cita (p. ej. texto entre corchetes)
        # Admite varias citas separadas por ";" dentro del mismo corchete
        partes = [p.strip() for p in contenido.split(";")]
        buenas = [p for p in partes if _normalizar(p) in validas]
        eliminadas.extend(p for p in partes if _normalizar(p) not in validas)
        return f"[{'; '.join(buenas)}]" if buenas else ""

    corregida = PATRON_CITA.sub(reemplazar, respuesta)
    corregida = re.sub(r"[ \t]+([.,;:])", r"\1", corregida)
    return corregida, eliminadas


def citas_usadas(respuesta: str) -> list[str]:
    """Lista las citas presentes en una respuesta."""
    usadas = []
    for m in PATRON_CITA.finditer(respuesta):
        for p in m.group(1).split(";"):
            if parece_cita(p):
                usadas.append(p.strip())
    return usadas
