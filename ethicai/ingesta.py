"""Ingesta de documentos: PDF -> fragmentos con metadatos.

Cada documento se divide respetando su estructura interna, para que
cada fragmento contenga un principio completo:

- Carta de la FIP: un fragmento por artículo numerado.
- Código de la SPJ: un fragmento por pauta (viñeta) dentro de cada
  uno de sus cuatro principios.
- Recomendación de la UNESCO: un fragmento por párrafo numerado.

Si un documento no coincide con ninguno de esos formatos se usa una
división genérica por ventanas de ~150 palabras.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, asdict
from functools import lru_cache
from pathlib import Path

from pypdf import PdfReader


@dataclass
class Fragmento:
    id: str          # identificador único, p. ej. "fip-05"
    etiqueta: str    # cita que el modelo debe usar, p. ej. "FIP, art. 5"
    documento: str   # nombre del documento
    apartado: str    # artículo, principio o párrafo
    texto: str
    archivo: str = ""  # PDF de origen (clave en data/fuentes/catalogo.json)
    pagina: int = 0    # página del PDF donde empieza el fragmento (0 = desconocida)

    def a_dict(self) -> dict:
        return asdict(self)


DOCUMENTOS = {
    "fip": "Carta Mundial de Ética para Periodistas (FIP, 2019)",
    "spj": "Código de Ética de la SPJ (2026)",
    "unesco": "Recomendación sobre la ética de la IA (UNESCO, 2021)",
}

# Principios de la SPJ: encabezado en el PDF -> nombre en español
PRINCIPIOS_SPJ = [
    (r"seek truth and report it", "Buscar la verdad"),
    (r"minimize harm", "Minimizar el daño"),
    (r"act independently", "Actuar con independencia"),
    (r"be accountable and transparent", "Rendir cuentas con transparencia"),
]


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------

def extraer_paginas(ruta: Path) -> list[str]:
    """Texto de cada página de un PDF."""
    estado = Path(ruta).stat()
    return list(_paginas(str(ruta), estado.st_mtime_ns, estado.st_size))


@lru_cache(maxsize=64)
def _paginas(ruta: str, _modificado: int, _tamano: int) -> tuple[str, ...]:
    # Leer un PDF largo (la Ley 26.522 tiene 226 páginas) lleva segundos: se
    # guarda mientras el archivo no cambie (misma fecha y tamaño)
    return tuple((p.extract_text() or "") for p in PdfReader(ruta).pages)


def extraer_texto(ruta: Path) -> str:
    """Extrae el texto de un PDF página por página."""
    return "\n".join(extraer_paginas(ruta))


_ENCABEZADO_ARTICULO = re.compile(r"\s*(?:NOTA\s+)?(?:ART[ÍI]CULO|Art[íi]culo|Art\.?)\s*#", re.I)


def quitar_encabezados(paginas: list[str], bordes: int = 3) -> list[str]:
    """Quita encabezados y pies de página repetidos y los números de página.

    Una línea de los bordes de la página (las primeras o últimas `bordes`) se
    considera encabezado si aparece en al menos el 40 % de las páginas (los
    libros alternan encabezados en las páginas pares e impares); un número
    solo en esos bordes, número de página. En documentos largos también se
    quitan los títulos cortos de la parte que se repiten arriba de muchas
    páginas ("decreto 1225/2010", "notaS"). Un encabezado de artículo nunca se
    quita. Las líneas se comparan sin
    sus cifras, porque algunos encabezados llevan dentro el número de página
    ("Ley 1581 de 2012 5 EVA - Gestor Normativo"). Con menos de 3 páginas no se
    toca nada, porque no hay forma de saber qué se repite."""
    if len(paginas) < 3:
        return paginas
    lineas = [p.split("\n") for p in paginas]
    def forma(linea: str) -> str:
        return re.sub(r"\d+", "#", linea.strip())

    veces: dict[str, int] = {}
    for ls in lineas:
        for l in {forma(x) for x in ls[:bordes] + ls[-bordes:] if x.strip()}:
            veces[l] = veces.get(l, 0) + 1
    total = len(paginas)
    # Un número solo se juzga aparte (número de página o no): como "forma"
    # quita las cifras, "02", "05" y "08" contarían como la misma línea
    repetidas = {l for l, n in veces.items()
                 if l != "#" and not _ENCABEZADO_ARTICULO.match(l)
                 and (n >= max(3, total * 0.4)
                      or (len(l.split()) <= 3 and n >= max(15, total * 0.08)))}

    def sobra(linea: str) -> bool:
        x = linea.strip()
        # "02" no es un número de página: suele numerar un principio o un hallazgo
        return not x or forma(x) in repetidas or bool(re.fullmatch(r"[1-9]\d{0,3}", x))

    limpias = []
    for ls in lineas:
        inicio, fin = 0, len(ls)
        while inicio < min(fin, bordes + 2) and sobra(ls[inicio]):
            inicio += 1
        while fin > max(inicio, len(ls) - bordes - 2) and sobra(ls[fin - 1]):
            fin -= 1
        limpias.append("\n".join(ls[inicio:fin]))
    return limpias


def _compacto(texto: str) -> str:
    """Texto sin espacios, guiones ni mayúsculas, para comparar con el PDF."""
    return re.sub(r"[\s\-­]+", "", texto).lower()


def asignar_paginas(frags: list[Fragmento], paginas: list[str]) -> None:
    """Anota en cada fragmento la página donde empieza.

    Busca el comienzo del fragmento (ya limpio) en el texto compacto de cada
    página. Si no lo encuentra, por ejemplo por texto en negrita duplicado,
    prueba con otro trozo y, si tampoco, hereda la página del anterior."""
    compactas = [_compacto(colapsar_negrita_doble(p)) for p in paginas]
    anterior = 1 if paginas else 0
    for f in frags:
        palabras = f.texto.split()
        pagina = 0
        for desde in (0, 8, 20):
            muestra = _compacto(" ".join(palabras[desde:desde + 8]))
            if len(muestra) < 15:
                continue
            # Se empieza en la página del fragmento anterior: los fragmentos van en orden
            orden = list(range(max(anterior - 1, 0), len(compactas))) + list(range(0, max(anterior - 1, 0)))
            pagina = next((i + 1 for i in orden if muestra in compactas[i]), 0)
            if pagina:
                break
        f.pagina = pagina or anterior
        anterior = f.pagina


def limpiar(texto: str) -> str:
    """Une líneas cortadas y normaliza espacios."""
    texto = texto.replace("­", "")              # guiones blandos
    texto = re.sub(r"-\n(?=[a-záéíóúñ])", "", texto)  # palabras partidas
    texto = re.sub(r"\s+", " ", texto)
    return texto.strip()


def tipo_documento(nombre_archivo: str) -> str:
    """Deduce el tipo de documento a partir del nombre del archivo."""
    n = nombre_archivo.lower()
    if "spj" in n:
        return "spj"
    if "fip" in n or "ifj" in n or "carta" in n:
        return "fip"
    if "unesco" in n or "recomendaci" in n:
        return "unesco"
    return "generico"


def dividir_numerados(texto: str, max_numero: int = 400, limpio: bool = True) -> list[tuple[int, str]]:
    """Divide un texto en bloques numerados 1., 2., 3., ...

    Solo acepta un número como inicio de bloque si es el siguiente de
    la secuencia, lo que evita cortes falsos por notas al pie, fechas
    o listas internas.
    """
    candidatos = list(re.finditer(r"(?:(?<=\n)|^)\s*(\d{1,3})\s*\.\s+(?=\S)", texto))
    bloques: list[tuple[int, int]] = []  # (numero, posicion)
    esperado = 1
    for m in candidatos:
        n = int(m.group(1))
        if n == esperado and n <= max_numero:
            bloques.append((n, m.start()))
            esperado += 1
    resultado = []
    for i, (n, inicio) in enumerate(bloques):
        fin = bloques[i + 1][1] if i + 1 < len(bloques) else len(texto)
        cuerpo = texto[inicio:fin]
        cuerpo = re.sub(r"^\s*\d{1,3}\s*\.\s+", "", cuerpo, count=1)
        resultado.append((n, limpiar(cuerpo) if limpio else cuerpo))
    return resultado


def ventanas(texto: str, palabras: int = 150, solape: int = 30) -> list[str]:
    tokens = limpiar(texto).split(" ")
    paso = max(1, palabras - solape)
    # Una última ventana que cabría entera en el solape de la anterior no aporta nada
    return [" ".join(tokens[i:i + palabras]) for i in range(0, len(tokens), paso)
            if tokens[i:i + palabras] and (i == 0 or len(tokens) - i > solape)]


# ---------------------------------------------------------------------------
# Divisores por documento
# ---------------------------------------------------------------------------

def es_negrita_doble(palabra: str, minimo: int = 4) -> bool:
    """True si la palabra viene con cada carácter repetido ("EEll" = "El").

    Pasa con textos en negrita que el PDF dibuja dos veces. Se admite un
    guion suelto (corte de línea): "ppeerrii-ooddiissttaa". Para detectar se
    exigen 4 caracteres; dentro de un bloque ya detectado basta con 2 ("yy")."""
    partes = palabra.split("-")
    return (len(palabra.replace("-", "")) >= minimo
            and all(p and len(p) % 2 == 0 and p[0::2] == p[1::2] for p in partes))


def colapsar_negrita_doble(texto: str) -> str:
    return " ".join("".join(p[0::2] for p in w.split("-")) if es_negrita_doble(w, 2) else w
                    for w in texto.split(" "))


def fragmentar_fip(texto: str) -> list[Fragmento]:
    frags = []
    preambulo = ""
    for n, cuerpo in dividir_numerados(texto, max_numero=16):
        if n == 16:
            # El preámbulo (en negrita doble en el PDF) y la nota final quedan
            # pegados al último artículo: se separan
            palabras = cuerpo.split(" ")
            corte = next((i for i, w in enumerate(palabras) if es_negrita_doble(w)), None)
            if corte is not None:
                preambulo = colapsar_negrita_doble(" ".join(palabras[corte:]))
                cuerpo = " ".join(palabras[:corte])
        frags.append(Fragmento(
            id=f"fip-{n:02d}", etiqueta=f"FIP, art. {n}",
            documento=DOCUMENTOS["fip"], apartado=f"Artículo {n}", texto=cuerpo))
    if preambulo:
        frags.insert(0, Fragmento(
            id="fip-preambulo", etiqueta="FIP, Preámbulo",
            documento=DOCUMENTOS["fip"], apartado="Preámbulo", texto=preambulo))
    return frags


def separar_titulos(bloque: str) -> tuple[str, str]:
    """Separa del final de un bloque los títulos de sección y números de página.

    En el PDF de la UNESCO los títulos ("ÁMBITO DE ACTUACIÓN 9: ...") quedan
    pegados al final del párrafo anterior. El texto de un párrafo termina en
    una línea con punto, punto y coma o dos puntos; lo que sigue es título.
    Devuelve (texto, título)."""
    lineas = [l for l in bloque.split("\n") if not re.fullmatch(r"\s*\d{1,3}\s*", l)]
    fin = max((i for i, l in enumerate(lineas) if re.search(r"[.;:]\s*$", l)), default=len(lineas) - 1)
    texto = "\n".join(lineas[:fin + 1])
    titulo = limpiar(" ".join(lineas[fin + 1:]))
    return texto, titulo


def nombre_seccion(titulo: str) -> str:
    """Título legible: "ÁMBITO DE ACTUACIÓN 9: COMUNICACIÓN E INFORMACIÓN" ->
    "Ámbito de actuación 9: Comunicación e información"."""
    m = re.search(r"ÁMBITO DE ACTUACIÓN\s+(\d+)\s*:\s*(.+)", titulo)
    if m:
        return f"Ámbito de actuación {m.group(1)}: {m.group(2).strip().capitalize()}"
    # "III.1 VALORES Respeto, ..." -> "Valores: Respeto, ..."
    m = re.match(r"III\.\d\.?\s+(VALORES|PRINCIPIOS)\s+(.+)", titulo)
    if m:
        return f"{m.group(1).capitalize()}: {m.group(2).strip()}"
    titulo = re.sub(r"\b([IVX]+(?:\.\d)?)\s*\.?\s+", r"\1. ", titulo, count=1)
    return titulo[:1].upper() + titulo[1:].lower() if titulo.isupper() else titulo


def fragmentar_unesco(texto: str) -> list[Fragmento]:
    # El PDF trae portada, índice, el preámbulo de la Conferencia General
    # (que termina con su propia lista 1., 2., 3.) y luego la Recomendación,
    # cuya numeración vuelve a empezar en 1.
    inicio = re.search(r"\n\s*1\s*\.\s+La presente Recomendaci", texto)
    if not inicio:
        return []
    cuerpo = texto[inicio.start():]
    frags = []

    pre = list(re.finditer(r"Pre[áa]mbulo\s*\n\s*La Conferencia General", texto[:inicio.start()]))
    if pre:
        preambulo, _ = separar_titulos(texto[pre[-1].start():inicio.start()])
        preambulo = re.sub(r"^Pre[áa]mbulo\s*", "", preambulo)
        preambulo = re.sub(r"\s+[IVX]+\.\s*$", "", preambulo)  # "I." del título siguiente
        for k, parte in enumerate(ventanas(preambulo), start=1):
            frags.append(Fragmento(
                id=f"unesco-preambulo-{k:02d}", etiqueta=f"UNESCO, Preámbulo, parte {k}",
                documento=DOCUMENTOS["unesco"], apartado="Preámbulo", texto=parte))

    seccion = "I. Ámbito de aplicación"
    for n, bloque in dividir_numerados(cuerpo, max_numero=200, limpio=False):
        texto_parrafo, titulo = separar_titulos(bloque)
        texto_parrafo = limpiar(texto_parrafo)
        if len(texto_parrafo.split()) >= 8:  # descarta restos sueltos
            frags.append(Fragmento(
                id=f"unesco-{n:03d}", etiqueta=f"UNESCO, párr. {n}",
                documento=DOCUMENTOS["unesco"], apartado=f"Párrafo {n} ({seccion})",
                texto=texto_parrafo))
        if titulo:
            # Un título puede traer sección y subsección ("III.1 VALORES Respeto...");
            # se prefiere el ámbito de actuación o, si no, el título completo
            seccion = nombre_seccion(titulo)[:160]
    return frags


def fragmentar_spj(texto: str) -> list[Fragmento]:
    # Localiza el inicio de cada principio
    posiciones = []
    for patron, nombre in PRINCIPIOS_SPJ:
        m = re.search(r"(?im)^\s*" + patron + r"\s*$", texto)
        if m:
            posiciones.append((m.start(), m.end(), nombre))
    posiciones.sort()
    frags = []

    # Preámbulo
    if posiciones:
        preambulo = limpiar(texto[:posiciones[0][0]])
        preambulo = re.sub(r"^.*?Preamble\s*", "", preambulo, flags=re.I)
        if preambulo:
            frags.append(Fragmento(
                id="spj-preambulo", etiqueta="SPJ, Preámbulo",
                documento=DOCUMENTOS["spj"], apartado="Preámbulo", texto=preambulo))

    for i, (_, fin_titulo, nombre) in enumerate(posiciones):
        fin = posiciones[i + 1][0] if i + 1 < len(posiciones) else len(texto)
        seccion = texto[fin_titulo:fin]
        partes = re.split(r"[►▸•]", seccion)
        introduccion = limpiar(partes[0])
        clave = re.sub(r"\W+", "-", nombre.lower()).strip("-")
        if introduccion:
            frags.append(Fragmento(
                id=f"spj-{clave}-0", etiqueta=f"SPJ, {nombre}",
                documento=DOCUMENTOS["spj"], apartado=nombre, texto=introduccion))
        for j, pauta in enumerate(partes[1:], start=1):
            pauta = limpiar(pauta)
            # La nota final del código queda pegada a la última pauta
            pauta = re.split(r"The SPJ Code of Ethics is a statement", pauta)[0].strip()
            if pauta:
                frags.append(Fragmento(
                    id=f"spj-{clave}-{j}", etiqueta=f"SPJ, {nombre}, pauta {j}",
                    documento=DOCUMENTOS["spj"], apartado=f"{nombre}, pauta {j}",
                    texto=pauta))
    return frags


def dividir_articulos(texto: str, salto_maximo: int = 3) -> list[tuple[str, str]]:
    """Divide por encabezados "Artículo 1", "Art. 2º", "Art 3", "Art. 55-A" y por
    las notas de una ley ("NOTA artículo 4º")...

    Los números deben ir en orden; se admite un salto corto (artículos vetados
    o derogados que no figuran; las notas pueden saltar cualquier número) y los artículos con letra que siguen a su
    número ("55-A", "55-B"), que añaden las reformas. Devuelve el número como
    texto ("9", "55-A") y el cuerpo del artículo."""
    candidatos = re.finditer(
        r"(?:(?<=\n)|^)\s*(?:NOTA\s+[Aa]rt[íi]culos?|ART[ÍI]CULO|Art[íi]culo|Art\.?)\s*(\d{1,3})(?:[º°ª]|\b)"
        r"(?:\s*-\s*([A-Z])\b|\s+(bis|ter|quater)\b)?[ º°ª.:\-–]*", texto)
    bloques, ultimo, letra, latino = [], 0, "", ""
    for m in candidatos:
        n, sufijo, agregado = int(m.group(1)), m.group(2) or "", m.group(3) or ""
        nota = m.group(0).lstrip().startswith("NOTA")
        if agregado:  # "Artículo 14 bis", agregado por una reforma tras el 14
            orden = ("", "bis", "ter", "quater")
            valido = n == ultimo and orden.index(agregado) == orden.index(latino) + 1
            if valido:
                bloques.append((f"{n} {agregado}", m.start(), m.end()))
                latino = agregado
            continue
        if sufijo:
            valido = n == ultimo and ord(sufijo) == (ord(letra) + 1 if letra else ord("A"))
        elif nota:  # solo se anotan algunos artículos: basta con que vayan en orden
            valido = n > ultimo
        else:
            valido = ultimo < n <= ultimo + 1 + salto_maximo
        if valido:
            bloques.append((f"{n}-{sufijo}" if sufijo else str(n), m.start(), m.end()))
            ultimo, letra, latino = n, sufijo, ""
    resultado = []
    for i, (numero, _, fin_encabezado) in enumerate(bloques):
        fin = bloques[i + 1][1] if i + 1 < len(bloques) else len(texto)
        resultado.append((numero, limpiar(texto[fin_encabezado:fin])))
    return resultado


# Títulos de sección sin número que suelen cerrar una guía. Los anexos y casos
# de uso abren un bloque nuevo: sus secciones vuelven a numerarse desde 1.
_SECCION_LIBRE = re.compile(
    r"^(GLOSARIO|SIGLAS(?: Y ACR[ÓO]NIMOS)?|ACR[ÓO]NIMOS|BIBLIOGRAF[ÍI]A|REFERENCIAS(?: BIBLIOGR[ÁA]FICAS)?"
    r"|ANEXOS?\b[^a-záéíóúñ]*|CASO DE USO\b[^a-záéíóúñ]*)$")
_SIN_INTERES = re.compile(r"^(SIGLAS|ACR[ÓO]NIMOS|BIBLIOGRAF|REFERENCIAS)")
_SECCION_NUMERADA = re.compile(r"^(\d{1,2}(?:\.\d{1,2}){0,3})(\.?)\s+(\S.*)$")


def _es_mayusculas(texto: str) -> bool:
    letras = [c for c in texto if c.isalpha()]
    return len(letras) >= 3 and all(c.isupper() for c in letras)


_LINEA_INDICE = re.compile(r"\.{4,}|\.{3}\s*\d+\s*$|…\s*\d+\s*$")


def dividir_secciones(texto: str) -> list[tuple[str, str, str]]:
    """Divide una guía por secciones numeradas ("2.1.", "3.2.1.") y por títulos
    sin número como "GLOSARIO" o "CASO DE USO...".

    Devuelve (etiqueta, título, cuerpo); la etiqueta es "secc. 2.1", el nombre
    de una sección sin número ("Glosario") o, dentro de un anexo, ambos
    ("Caso de uso ilustrativo, secc. 1.2"). Un primer nivel ("1. TÍTULO") cuenta
    si está en mayúsculas o si sigue la numeración de los anteriores (después
    de la sección 2 viene "3. Recomendaciones") y no la de una lista que se
    está enumerando ("1. Centralidad", "2. ...", "3. ...", "4. ..."). Las secciones de siglas y bibliografía se descartan."""
    lineas = texto.split("\n")
    secciones: list[list] = []          # [etiqueta, título, líneas del cuerpo]
    bloque = ""
    ultimo_primer_nivel = 0
    ultimo_de_lista = 0                 # "1.", "2."... de una lista dentro de una sección
    i = 0
    while i < len(lineas):
        linea = lineas[i].replace("\t", " ").strip()
        indice = _LINEA_INDICE.search(linea)   # "1. INTRODUCCIÓN.......2", no "¿Y ahora qué...?"
        libre = _SECCION_LIBRE.match(linea) if not indice else None
        m = _SECCION_NUMERADA.match(linea) if not libre else None
        titulo = etiqueta = None
        if libre:
            titulo = linea.rstrip(":").strip()
            nombre = titulo.capitalize()
            if not _SIN_INTERES.match(titulo):
                if re.match(r"ANEXO|CASO", titulo):
                    bloque, ultimo_primer_nivel = nombre, 0
            etiqueta = nombre
        elif m and not indice and len(linea) < 120:
            numero, punto, resto = m.groups()
            nivel_alto = "." in numero
            inicial = resto.lstrip("¿¡\"“«")[:1]
            sigue = (not nivel_alto and int(numero) == ultimo_primer_nivel + 1
                     and not (ultimo_de_lista and int(numero) == ultimo_de_lista + 1))
            if inicial.isupper() and (nivel_alto or (punto and (_es_mayusculas(resto) or sigue))):
                if not nivel_alto:
                    ultimo_primer_nivel, ultimo_de_lista = int(numero), 0
                titulo = re.sub(r"\s+", " ", resto)
                etiqueta = f"secc. {numero}"
                if bloque:
                    etiqueta = f"{bloque}, {etiqueta}"
            elif not nivel_alto:
                ultimo_de_lista = int(numero)
        if titulo is None:
            if secciones:
                secciones[-1][2].append(lineas[i])
            i += 1
            continue
        # Un título en mayúsculas puede seguir en las líneas siguientes
        i += 1
        if _es_mayusculas(titulo):
            while i < len(lineas) and _es_mayusculas(lineas[i]) and len(lineas[i].strip()) < 80 \
                    and not _SECCION_LIBRE.match(lineas[i].strip()) \
                    and not _SECCION_NUMERADA.match(lineas[i].strip()):
                titulo += " " + lineas[i].strip()
                i += 1
        descartar = bool(libre and _SIN_INTERES.match(titulo))
        secciones.append([etiqueta, titulo, [], descartar])
    resultado = []
    for etiqueta, titulo, cuerpo, descartar in secciones:
        cuerpo = limpiar("\n".join(cuerpo))
        if not descartar and len(cuerpo.split()) >= 8:
            resultado.append((etiqueta, titulo, cuerpo))
    return resultado


def _clave(numero) -> str:
    """Parte del id de un fragmento: 7 -> "007", "55-A" -> "055a", "14 bis" -> "014bis"."""
    n, _, sufijo = str(numero).replace(" ", "-").partition("-")
    return f"{int(n):03d}{sufijo.lower()}"


_SIN_TEXTO = re.compile(r"\(\s*(?:VETADO|vetado|Vetado|Revocado|Revogado|Derogado|Suprimido)", re.I)


def _en_trozos(cuerpo: str) -> list[str]:
    """Una unidad muy larga se parte en ventanas para no diluir la búsqueda."""
    return ventanas(cuerpo, palabras=220, solape=40) if len(cuerpo.split()) > 260 else [cuerpo]


def _por_unidades(texto, dividir, abreviatura, apartado, sigla, documento, base,
                  minimo: int = 5) -> list[Fragmento]:
    """Un fragmento por artículo o numeral, si hay al menos `minimo` con texto."""
    # Los artículos vetados o derogados no tienen texto propio
    partes = [(n, t) for n, t in dividir(texto)
              if len(t.split()) >= 8 and not _SIN_TEXTO.match(t)]
    if len(partes) < minimo:  # no es una estructura numerada real, sino una lista suelta
        return []
    frags = []
    for n, cuerpo in partes:
        trozos = _en_trozos(cuerpo)
        for k, trozo in enumerate(trozos, start=1):
            varios = len(trozos) > 1
            frags.append(Fragmento(
                id=f"{base}-{_clave(n)}" + (f"-{k}" if varios else ""),
                etiqueta=f"{sigla}, {abreviatura} {n}" + (f" ({k})" if varios else ""),
                documento=documento, apartado=f"{apartado} {n}", texto=trozo))
    return frags


def _por_secciones(texto, sigla, documento, base) -> list[Fragmento]:
    """Un fragmento por sección, si la guía tiene al menos 3 subsecciones (2.1...)."""
    secciones = dividir_secciones(texto)
    if sum(1 for e, _, _ in secciones if re.search(r"secc\. \d+\.\d", e)) < 3:
        return []
    frags = []
    for etiqueta, titulo, cuerpo in secciones:
        apartado = (etiqueta.replace("secc.", "Sección") + ". " + titulo) if "secc." in etiqueta else etiqueta
        clave = re.sub(r"[^a-z0-9]+", "-", etiqueta.lower().replace("secc.", "s")).strip("-")
        trozos = _en_trozos(cuerpo)
        for k, trozo in enumerate(trozos, start=1):
            varios = len(trozos) > 1
            frags.append(Fragmento(
                id=f"{base}-{clave}" + (f"-{k}" if varios else ""),
                etiqueta=f"{sigla}, {etiqueta}" + (f" ({k})" if varios else ""),
                documento=documento, apartado=apartado, texto=trozo))
    return frags


def fragmentar_generico(texto: str, nombre: str, ficha: dict | None = None) -> list[Fragmento]:
    """Para documentos sin un formato conocido (p. ej. los que se agreguen al corpus).

    Se prueba, en este orden: artículos ("Artículo 1", "Art. 2º"), secciones
    numeradas de una guía ("2.1.", "3.2.1.") y numerales ("1.", "2."); con la
    primera estructura que aparezca se hace un fragmento por unidad. Si no hay
    ninguna, ventanas de ~150 palabras. La sigla y el nombre salen del catálogo."""
    from ethicai.catalogo import ficha_de, nombre_completo
    ficha = ficha or ficha_de({}, nombre)
    sigla = ficha.get("sigla") or Path(nombre).stem
    documento = nombre_completo(ficha) or sigla
    base = _slug(sigla) or "doc"

    # Informes con infografías: su numeración no es una estructura fiable
    solo_ventanas = ficha.get("division") == "ventanas"
    partes = ficha.get("partes") or []
    if not partes:
        return _ids_unicos(_fragmentar_bloque(texto, sigla, documento, base, solo_ventanas=solo_ventanas))
    if ficha.get("capitular"):
        # La capital de un párrafo puede quedar junto al número del siguiente
        # ("P 03"): se separa para que cada una vaya con su bloque
        texto = re.sub(r"(?m)^([A-ZÁÉÍÓÚÑ]) (\d{1,2})$", r"\1\n\2", texto)
    frags = []
    for parte, bloque in dividir_partes(texto, partes):
        if parte.get("omitir"):
            continue
        nombre_parte = parte.get("nombre")
        if not nombre_parte:
            frags += _fragmentar_bloque(bloque, sigla, documento, base, minimo=1,
                                        solo_ventanas=solo_ventanas)
            continue
        # Un título corto ("ANEXO I", "NOTAS") ya va en la cita
        primera, _, resto = bloque.partition("\n")
        if len(primera.strip()) <= 30:
            bloque = resto
        if ficha.get("capitular"):
            bloque = _recuperar_capitular(bloque)
        clave = _slug(nombre_parte)
        titulo = f"{nombre_parte[:1].upper()}{nombre_parte[1:]}"
        de_la_parte = _fragmentar_bloque(bloque, f"{sigla}, {nombre_parte}", documento,
                                         f"{base}-{clave}", minimo=1, solo_ventanas=solo_ventanas)
        if de_la_parte and all(f.apartado.startswith("Parte ") for f in de_la_parte):
            # Sin estructura propia: "Guía ADEPA, principio 04" o
            # "ADEPA 2026, hallazgo 04 (2)", en lugar de "..., parte 2"
            varios = len(de_la_parte) > 1
            for k, f in enumerate(de_la_parte, start=1):
                sufijo = f" ({k})" if varios else ""
                f.etiqueta, f.apartado = f"{sigla}, {nombre_parte}{sufijo}", f"{titulo}{sufijo}"
            frags += de_la_parte
            continue
        for f in de_la_parte:
            f.apartado = f"{titulo}. {f.apartado}"
            frags.append(f)
    return _ids_unicos(frags)


def _recuperar_capitular(bloque: str) -> str:
    """En algunos diseños la letra capital del primer párrafo se extrae aparte,
    al final del bloque: "ransparentar y explicitar... T" -> "Transparentar y
    explicitar..."."""
    lineas = bloque.rstrip().split("\n")
    if len(lineas) > 1 and re.fullmatch(r"[A-ZÁÉÍÓÚÑ]", lineas[-1].strip()):
        letra, resto = lineas[-1].strip(), "\n".join(lineas[:-1]).lstrip()
        if resto[:1].islower():
            return letra + resto
    return bloque


def _slug(texto: str) -> str:
    """"Constitución Argentina" -> "constitucion-argentina" (para los id)."""
    sin_tildes = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", sin_tildes.lower()).strip("-")


def _ids_unicos(frags: list[Fragmento]) -> list[Fragmento]:
    """La sección 1 partida en trozos ("s-1-1", "s-1-2") puede coincidir con
    las secciones 1.1 y 1.2: el id repetido recibe una letra ("s-1-1-b")."""
    vistos: set[str] = set()
    for f in frags:
        original, letra = f.id, "b"
        while f.id in vistos:
            f.id, letra = f"{original}-{letra}", chr(ord(letra) + 1)
        vistos.add(f.id)
    return frags


def dividir_partes(texto: str, partes: list[dict]) -> list[tuple[dict, str]]:
    """Separa un documento que reúne varias normas (una ley y sus decretos, una
    resolución y su anexo) según la ficha del catálogo.

    Cada parte se indica con "inicio", una expresión regular que reconoce la
    primera línea de la parte, y "nombre", que se añade a las citas
    ("Ley 26.522, reglamentación, art. 68"); "omitir": true la deja fuera (p. ej.
    un decreto que solo promulga la ley). Las partes se buscan en orden y las
    líneas del índice ("....") no cuentan. El texto anterior a la primera parte
    es el cuerpo principal, sin nombre."""
    cortes, desde = [], 0
    for parte in partes:
        patron = re.compile(parte["inicio"])
        posicion = 0
        for linea in texto.split("\n"):
            limpia = linea.replace("\t", " ").strip()
            if posicion >= desde and not _LINEA_INDICE.search(limpia) and patron.search(limpia):
                cortes.append((posicion, parte))
                desde = posicion + 1
                break
            posicion += len(linea) + 1
    resultado = [({}, texto[:cortes[0][0]] if cortes else texto)]
    for i, (posicion, parte) in enumerate(cortes):
        fin = cortes[i + 1][0] if i + 1 < len(cortes) else len(texto)
        resultado.append((parte, texto[posicion:fin]))
    return resultado


def _fragmentar_bloque(texto, sigla, documento, base, minimo: int = 5,
                       solo_ventanas: bool = False) -> list[Fragmento]:
    """Artículos, secciones de una guía o numerales; si no hay estructura,
    ventanas de ~150 palabras ("parte 1", "parte 2"...)."""
    frags = [] if solo_ventanas else (
        _por_unidades(texto, dividir_articulos, "art.", "Artículo", sigla, documento, base, minimo)
        or _por_secciones(texto, sigla, documento, base)
        or _por_unidades(texto, dividir_numerados, "núm.", "Numeral", sigla, documento, base))
    if frags:
        return frags
    return [Fragmento(id=f"{base}-{i:03d}", etiqueta=f"{sigla}, parte {i}",
                      documento=documento, apartado=f"Parte {i}", texto=t)
            for i, t in enumerate(ventanas(texto), start=1) if len(t.split()) >= 8]


def fragmentar(texto: str, nombre_archivo: str, ficha: dict | None = None) -> list[Fragmento]:
    # Con ficha, el formato lo decide su sigla: un documento nuevo llamado
    # "Carta-..." no debe tratarse como la Carta de la FIP. Sin ficha, el nombre.
    sigla = str((ficha or {}).get("sigla") or "").lower()
    tipo = (sigla if sigla in DOCUMENTOS else "generico") if sigla else tipo_documento(nombre_archivo)
    if tipo == "fip":
        frags = fragmentar_fip(texto)
    elif tipo == "spj":
        frags = fragmentar_spj(texto)
    elif tipo == "unesco":
        frags = fragmentar_unesco(texto)
    else:
        frags = []
    # Si el formato esperado no se reconoce, se usa la división genérica
    return frags or fragmentar_generico(texto, nombre_archivo, ficha)


def nombrar_por_pagina(frags: list[Fragmento]) -> None:
    """Los bloques de un texto sin estructura se citan por su página.

    "Chequeado, parte 10" no le dice nada al lector; "Chequeado, pág. 4"
    le dice dónde buscarlo. Si una página tiene varios bloques se numeran:
    "Chequeado, pág. 4 (2)". Solo cambia la etiqueta y el apartado.
    """
    generico = re.compile(r", [Pp]arte \d+$")
    elegidos = [f for f in frags if f.pagina and generico.search(f.etiqueta)]
    por_pagina: dict[str, list[Fragmento]] = {}
    for f in elegidos:
        base = generico.sub(f", pág. {f.pagina}", f.etiqueta)
        por_pagina.setdefault(base, []).append(f)
    for base, grupo in por_pagina.items():
        for k, f in enumerate(grupo, 1):
            f.etiqueta = base + (f" ({k})" if len(grupo) > 1 else "")
            f.apartado = f.etiqueta.split(", ", 1)[1] if ", " in f.etiqueta else f.apartado


def cargar_fuentes(carpeta: Path) -> list[Fragmento]:
    """Lee todos los PDF de la carpeta y devuelve sus fragmentos."""
    from ethicai import catalogo
    fichas = catalogo.cargar(carpeta)
    fragmentos: list[Fragmento] = []
    for ruta in sorted(carpeta.glob("*.pdf")):
        paginas = extraer_paginas(ruta)
        texto = "\n".join(quitar_encabezados(paginas))
        frags = fragmentar(texto, ruta.name, catalogo.ficha_de(fichas, ruta.name))
        asignar_paginas(frags, paginas)
        nombrar_por_pagina(frags)
        for f in frags:
            f.archivo = ruta.name
        fragmentos.extend(frags)
    return fragmentos


if __name__ == "__main__":
    import sys
    from ethicai.config import CARPETA_FUENTES

    carpeta = Path(sys.argv[1]) if len(sys.argv) > 1 else CARPETA_FUENTES
    frags = cargar_fuentes(carpeta)
    for f in frags:
        print(f"[{f.etiqueta}] {f.texto[:90]}...")
    print(f"\nTotal: {len(frags)} fragmentos")
