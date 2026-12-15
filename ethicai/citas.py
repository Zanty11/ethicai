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
# Una cita que el modelo envolvió en comillas invertidas (`[FIP, art. 6]`)
_CITA_EN_CODIGO = re.compile(r"`\[([^\[\]\n`]{3,80})\]`")


def _normalizar(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", texto)
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", texto.lower()).strip(" .")


# "UNESCO, párr. 38, 40" o "FIP, art. 4 y 5": el modelo a veces junta en
# una sola cita varios párrafos del mismo documento.
_VARIOS_NUMEROS = re.compile(
    r"^(.*\b(?:p[aá]rr|para|parág|art|pauta|guideline|diretriz|parte|part|n[uú]m)\.?\s*)"
    r"(\d+(?:\s*(?:,|\by\b|\band\b|\be\b)\s*\d+)+)\s*$", re.I)


# Siglas de los documentos del corpus: una cita empieza por una de ellas
# ("FIP, art. 5"). Las de la FIP, la SPJ y la UNESCO están siempre; el índice
# registra además las de los documentos que se agreguen (ver Indice).
_SIGLAS_BASE = ("fip", "spj", "unesco")
_siglas: set[str] = set(_SIGLAS_BASE)
_patron_sigla = re.compile("")
_otra_cita = re.compile("")


def registrar_siglas(siglas) -> None:
    """Define qué siglas, además de FIP, SPJ y UNESCO, abren una cita."""
    global _siglas, _patron_sigla, _otra_cita
    _siglas = set(_SIGLAS_BASE) | {s.strip().lower() for s in siglas if s and s.strip()}
    alternativas = "|".join(sorted((re.escape(s) for s in _siglas), key=len, reverse=True))
    _patron_sigla = re.compile(rf"\s*(?:{alternativas})(?!\w)", re.I)
    # "UNESCO, párr. 2, UNESCO, Preámbulo, parte 3": dos citas separadas por coma
    _otra_cita = re.compile(rf",\s*(?=(?:{alternativas})(?!\w))", re.I)


def siglas_registradas() -> set[str]:
    return set(_siglas)


registrar_siglas([])


def separar(cita: str) -> list[str]:
    """Separa una cita compuesta en citas simples; si no lo es, la devuelve
    tal cual."""
    simples = []
    for parte in _otra_cita.split(cita.strip()):
        m = _VARIOS_NUMEROS.match(parte.strip())
        if m:
            simples += [m.group(1) + n for n in re.findall(r"\d+", m.group(2))]
        else:
            simples.append(parte.strip())
    return simples


def parece_cita(contenido: str) -> bool:
    """True si el texto entre corchetes tiene forma de cita a un código."""
    return bool(_patron_sigla.match(contenido))


def sin_codigo(texto: str) -> str:
    """Quita las comillas invertidas de las citas (`[FIP, art. 6]`): en
    Markdown serían código y no se convertirían en insignias."""
    return _CITA_EN_CODIGO.sub(
        lambda m: f"[{m.group(1)}]" if parece_cita(m.group(1)) else m.group(0), texto)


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
        partes = [s for p in contenido.split(";") for s in separar(p)]
        buenas = [p for p in partes if _normalizar(p) in validas]
        eliminadas.extend(p for p in partes if _normalizar(p) not in validas)
        return f"[{'; '.join(buenas)}]" if buenas else ""

    respuesta = sin_codigo(respuesta)
    corregida = PATRON_CITA.sub(reemplazar, respuesta)
    corregida = re.sub(r"[ \t]+([.,;:])", r"\1", corregida)
    return corregida, eliminadas


def clave(cita: str) -> str:
    """Forma normalizada de una cita (sin tildes, mayúsculas ni espacios de
    más) para emparejar la etiqueta que se ve en la respuesta con su
    fragmento. El panel de citas de la interfaz normaliza igual en JavaScript."""
    return _normalizar(cita)


def citas_usadas(respuesta: str) -> list[str]:
    """Lista las citas presentes en una respuesta."""
    usadas = []
    for m in PATRON_CITA.finditer(respuesta):
        for p in m.group(1).split(";"):
            if parece_cita(p):
                usadas.extend(separar(p))
    return usadas
