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


# "UNESCO, párr. 38, 40", "FIP, art. 4 y 5" o "LGPD, art. 4 (2), art. 7 (2)":
# el modelo a veces junta en una sola cita varios apartados del mismo documento.
_UNIDAD = (r"\b(?:p[aá]rr|para|parág|art|pauta|principio|hallazgo|guideline|diretriz|parte|part"
           r"|n[uú]m)s?\.?\s*")
_NUMERO = r"\d+(?:\s+bis\b)?(?:\s*\(\d+\))?"
_VARIOS_NUMEROS = re.compile(
    rf"^(.*?{_UNIDAD})({_NUMERO}(?:\s*(?:,|\by\b|\band\b|\be\b)\s*(?:{_UNIDAD})?{_NUMERO})+)\s*$", re.I)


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
            unidad = re.sub(r"(?i)\b(art|pauta|principio|hallazgo|p[aá]rr)s(?=\.?\s*$)", r"\1", m.group(1))
            simples += [unidad + n for n in re.findall(_NUMERO, m.group(2), re.I)]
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


# "[art. 42]", "[principio 02]" o "[art. 42 de la Constitución Argentina]": el
# modelo a veces escribe solo el apartado, o lo pone delante del documento.
_APARTADO = re.compile(
    r"^(?:art(?:[ií]culo)?s?\.?|principios?|pautas?|p[aá]rr(?:afo)?\.?|hallazgo)\s*\d", re.I)
_DOC_DETRAS = re.compile(r"^(.+?)\s+(?:del?|de la|de el)\s+(.+)$", re.I)


def _sin_ceros(texto: str) -> str:
    """'principio 2' y 'principio 02' son lo mismo."""
    return re.sub(r"\b0+(\d)", r"\1", texto)


def _base(apartado: str) -> str:
    """'art. 43 (2)' -> 'art. 43': las partes de un mismo apartado."""
    return re.sub(r"\s*\(\d+\)$", "", apartado)


def _etiqueta_entera(contenido: str, antes: str, partes) -> str | None:
    contenido = contenido.strip()
    doc = ""
    d = _DOC_DETRAS.match(contenido)  # "art. 42 de la Constitución Argentina"
    if d and _APARTADO.match(d.group(1)):
        contenido, doc = d.group(1), _normalizar(d.group(2))
    if parece_cita(contenido) or not _APARTADO.match(contenido):
        return None
    buscado = _sin_ceros(_normalizar(contenido))
    candidatas = [(dc, e) for dc, ap, e in partes
                  if _sin_ceros(_base(ap)) == buscado or _sin_ceros(ap) == buscado]
    if doc:
        candidatas = [(dc, e) for dc, e in candidatas if dc == doc or doc in dc or dc in doc]
    if len({dc for dc, _ in candidatas}) > 1:  # mismo apartado en varios documentos
        antes = _normalizar(antes[-80:])
        candidatas = [(dc, e) for dc, e in candidatas if dc in antes]
    if not candidatas or len({dc for dc, _ in candidatas}) > 1:
        return None
    return candidatas[0][1]  # partes de un mismo apartado: la mejor ubicada


def completar(respuesta: str, etiquetas_validas: list[str]) -> str:
    """Completa las citas que solo dan el apartado con la etiqueta entera de
    un fragmento recuperado, cuando no hay duda de cuál es: "la Guía ADEPA
    [principio 02]" -> "la [Guía ADEPA, principio 02]". Si dos documentos
    tienen ese apartado, decide el que se nombra justo antes; si sigue
    habiendo duda, la cita se deja como está."""
    # (documento, apartado, etiqueta) de cada etiqueta "Documento, apartado"
    partes = [(_normalizar(e.split(", ", 1)[0]), _normalizar(e.split(", ", 1)[1]), e)
              for e in etiquetas_validas if ", " in e]
    salida, desde = [], 0
    for m in PATRON_CITA.finditer(respuesta):
        antes = respuesta[desde:m.start()]
        entera = _etiqueta_entera(m.group(1), respuesta[:m.start()], partes)
        if entera is None:
            salida += [antes, m.group(0)]
        else:
            # "la Guía ADEPA [principio 02]": el documento ya va en la etiqueta
            documento = entera.split(", ", 1)[0]
            recorte = antes.rstrip()
            if _normalizar(recorte).endswith(_normalizar(documento)):
                antes = recorte[:len(recorte) - len(documento)]
            salida += [antes, f"[{entera}]"]
        desde = m.end()
    salida.append(respuesta[desde:])
    return "".join(salida)


# "el [Constitución Argentina, art. 42] establece": el modelo concuerda el
# artículo con "artículo" o "principio", pero lo que se lee es el documento.
_FEMENINO = re.compile(
    r"\b(el|El|del|Del|al|Al)(\s+)(?=\[(?:Constituci[oó]n|Gu[ií]a|Ley|Lei|Disp\.|Disposici[oó]n|Res\."
    r"|Resoluci[oó]n|Carta|FIP|SPJ|UNESCO|FENAJ|LGPD)\b)")
_ARTICULO_FEMENINO = {"el": "la", "El": "La", "del": "de la", "Del": "De la", "al": "a la", "Al": "A la"}


def concordar(respuesta: str) -> str:
    """'el [Guía ADEPA, principio 02]' -> 'la [Guía ADEPA, principio 02]'."""
    return _FEMENINO.sub(lambda m: _ARTICULO_FEMENINO[m.group(1)] + m.group(2), respuesta)


# Guías, informes, códigos y políticas: recomiendan, no obligan. Pese a la regla
# del prompt, el modelo sigue escribiendo "la [Guía ADEPA, principio 01]
# propone..., exigiendo siempre supervisión humana".
_RECOMIENDA = re.compile(r"Gu[ií]a ADEPA|ADEPA 2026|UNESCO|Disp\. 2/2023|Chequeado|Todo Jujuy"
                         r"|MinTIC|\bFIP\b|\bSPJ\b|FENAJ")
_OBLIGA = re.compile(r"Constituci[oó]n|\bLey\b|\bLGPD\b|\bRes\. ", re.I)
_EXIGIR = {"exige": "pide", "exigen": "piden", "exigiendo": "pidiendo",
           "Exige": "Pide", "Exigen": "Piden", "Exigiendo": "Pidiendo"}
_VERBO_EXIGIR = re.compile(r"\b(" + "|".join(_EXIGIR) + r")\b")


def suavizar(respuesta: str) -> str:
    """En español, 'exige' -> 'pide' en las oraciones que solo citan guías o
    recomendaciones: lo que dice una ley se deja como está."""
    def oracion(o: str) -> str:
        if _RECOMIENDA.search(o) and not _OBLIGA.search(o):
            return _VERBO_EXIGIR.sub(lambda m: _EXIGIR[m.group(1)], o)
        return o
    # Fin de oración: punto seguido de mayúscula, o salto de línea ("art. 43"
    # no corta: después viene un número)
    partes = re.split(r"((?<=[.!?])\s+(?=[¿¡*\[A-ZÁÉÍÓÚÑ])|\n)", respuesta)
    return "".join(p if i % 2 else oracion(p) for i, p in enumerate(partes))


def verificar(respuesta: str, etiquetas_validas: list[str]) -> tuple[str, list[str]]:
    """Elimina las citas que no corresponden a fragmentos recuperados.

    Devuelve la respuesta corregida y la lista de citas eliminadas.
    """
    validas = {_normalizar(e) for e in etiquetas_validas}
    # "LGPD, art. 7" cuando se recuperó "LGPD, art. 7 (2)": vale su mejor parte
    por_base: dict[str, str] = {}
    for e in etiquetas_validas:
        por_base.setdefault(_normalizar(_base(e)), e)
    eliminadas: list[str] = []

    def reemplazar(m: re.Match) -> str:
        contenido = m.group(1)
        if not parece_cita(contenido):
            return m.group(0)  # no es una cita (p. ej. texto entre corchetes)
        # Admite varias citas separadas por ";" dentro del mismo corchete
        # ("LGPD, art. 4; art. 7": el documento se escribe solo en la primera)
        partes, documento = [], ""
        for p in (p.strip() for p in contenido.split(";")):
            if documento and not parece_cita(p) and _APARTADO.match(p):
                p = f"{documento}, {p}"
            documento = p.split(", ", 1)[0]
            partes += separar(p)
        partes = [p if _normalizar(p) in validas else por_base.get(_normalizar(p), p) for p in partes]
        partes = list(dict.fromkeys(partes))
        buenas = [p for p in partes if _normalizar(p) in validas]
        eliminadas.extend(p for p in partes if _normalizar(p) not in validas)
        return f"[{'; '.join(buenas)}]" if buenas else ""

    respuesta = concordar(completar(sin_codigo(respuesta), etiquetas_validas))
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
