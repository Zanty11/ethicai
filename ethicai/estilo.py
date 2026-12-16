"""Arranques de relleno: quita la primera frase cuando solo elogia la pregunta
("Es una pregunta excelente.", "¡Muy buena pregunta!") o la califica sin decir
nada ("Esta es una situación compleja que toca…", "Esta es una tensión clásica
en el periodismo digital:").

Los prompts ya lo prohíben, pero el modelo a veces lo hace igual; este filtro
lo garantiza. Es conservador: si la frase explica algo ("…, porque…"), se queda.
"""
from __future__ import annotations

import re

_SUSTANTIVOS = (
    r"pregunta|consulta|cuesti[oó]n|situaci[oó]n|tensi[oó]n|dilema|tema|caso|"
    r"distinci[oó]n|reflexi[oó]n|duda|debate|planteamiento|"
    r"pergunta|quest[aã]o|situa[cç][aã]o|tens[aã]o|"
    r"question|situation|tension|dilemma|issue|topic|point"
)
_ADJETIVOS = (
    r"excelente|buen[ao]|gran|clave|interesante|importante|pertinente|relevante|"
    r"actual|complej[ao]|cl[aá]sic[ao]|dif[ií]cil|delicad[ao]|fascinante|crucial|"
    r"fundamental|profund[ao]|habitual|com[uú]n|frecuente|necesari[ao]|"
    r"[oó]tima|boa|interessante|complex[ao]|cl[aá]ssic[ao]|"
    r"great|good|excellent|interesting|important|complex|tricky|difficult|"
    r"classic|delicate|fair|valid"
)
_INTENSIFICADOR = r"(?:muy|tan|realmente|bastante|muito|very|really|such\s+an?|quite)\s+"

# "¡Excelente pregunta!", "Muy buena pregunta.", "Great question!", "Ótima pergunta"
_ELOGIO_SUELTO = re.compile(
    rf"^(?:¡\s*)?(?:qu[eé]\s+|what\s+an?\s+)?(?:{_INTENSIFICADOR})?(?:{_ADJETIVOS})\s+"
    rf"(?:pregunta|consulta|pergunta|question)\b", re.I)

# "Es una pregunta excelente…", "Esta es una situación compleja que…",
# "That's a great question", "Essa é uma pergunta interessante"
_CALIFICACION = re.compile(
    rf"^(?:¡\s*)?(?:(?:es|esta\s+es|ésta\s+es|esa\s+es|este\s+es|ese\s+es|eso\s+es|"
    rf"[eé]|esta\s+[eé]|essa\s+[eé]|isso\s+[eé]|"
    rf"it'?s|it\s+is|this\s+is|that'?s|that\s+is)\s+)"
    rf"(?:una?|uma?|an?)\s+(?:{_INTENSIFICADOR})?"
    rf"(?:(?:{_ADJETIVOS})\s+(?:{_SUSTANTIVOS})\b"
    rf"|(?:{_SUSTANTIVOS})\s+(?:{_INTENSIFICADOR})?(?:{_ADJETIVOS})\b)", re.I)

_GRACIAS = re.compile(
    r"^(?:¡\s*)?(?:gracias\s+por\s+(?:tu|la|su|esta)\s+(?:pregunta|consulta)|"
    r"obrigad[oa]\s+pela\s+pergunta|thanks?\s+(?:you\s+)?for\s+(?:the|your|this)\s+question)",
    re.I)

# Si la frase da una razón, aporta algo y se queda
_RAZON = re.compile(r"\b(?:porque|ya\s+que|pues|dado\s+que|because|since|pois)\b", re.I)

# Fin de la primera frase: ". ", "! ", ": " o salto de línea
_FIN_FRASE = re.compile(r"(?<=[.!?:])\s+|\n+")

# Comienzos que pueden acabar en relleno: al escribir en vivo, se espera a que
# termine la frase antes de mostrarla, para que no aparezca y desaparezca
_SOSPECHOSO = re.compile(
    rf"^\s*(?:¡|qu[eé]\s|what\s|es\s|esta\s|ésta\s|esa\s|ese\s|este\s|eso\s|essa\s|"
    rf"isso\s|é\s|it'?s|it\s|this\s|that|gracias|obrigad|thank|"
    rf"(?:{_INTENSIFICADOR})|(?:{_ADJETIVOS})\s)", re.I)


def _es_relleno(frase: str) -> bool:
    frase = frase.strip().lstrip("*_ ")
    if _GRACIAS.match(frase) or _ELOGIO_SUELTO.match(frase):
        return True
    return bool(_CALIFICACION.match(frase)) and not _RAZON.search(frase)


def sin_relleno(texto: str) -> str:
    """Quita la primera frase si es un elogio a la pregunta o relleno."""
    original = texto
    texto = texto.lstrip()
    for _ in range(2):  # "¡Excelente pregunta! Es un tema delicado. …"
        corte = _FIN_FRASE.search(texto)
        if not corte or not _es_relleno(texto[:corte.start()]):
            break
        resto = texto[corte.end():].lstrip()
        if not resto:
            break
        # tras "…en el periodismo digital: el equilibrio…" la frase sigue en minúscula
        texto = resto[0].upper() + resto[1:]
    return texto if texto != original.lstrip() else original


def esperar_al_escribir(texto: str) -> bool:
    """True mientras la primera frase no ha terminado y podría ser relleno."""
    return not _FIN_FRASE.search(texto.lstrip()) and bool(_SOSPECHOSO.match(texto))
