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
from dataclasses import dataclass, asdict
from pathlib import Path

from pypdf import PdfReader


@dataclass
class Fragmento:
    id: str          # identificador único, p. ej. "fip-05"
    etiqueta: str    # cita que el modelo debe usar, p. ej. "FIP, art. 5"
    documento: str   # nombre del documento
    apartado: str    # artículo, principio o párrafo
    texto: str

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

def extraer_texto(ruta: Path) -> str:
    """Extrae el texto de un PDF página por página."""
    lector = PdfReader(str(ruta))
    paginas = [(p.extract_text() or "") for p in lector.pages]
    return "\n".join(paginas)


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


def dividir_numerados(texto: str, max_numero: int = 400) -> list[tuple[int, str]]:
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
        resultado.append((n, limpiar(cuerpo)))
    return resultado


def ventanas(texto: str, palabras: int = 150, solape: int = 30) -> list[str]:
    tokens = limpiar(texto).split(" ")
    paso = max(1, palabras - solape)
    return [" ".join(tokens[i:i + palabras]) for i in range(0, len(tokens), paso)
            if tokens[i:i + palabras]]


# ---------------------------------------------------------------------------
# Divisores por documento
# ---------------------------------------------------------------------------

def fragmentar_fip(texto: str) -> list[Fragmento]:
    frags = []
    for n, cuerpo in dividir_numerados(texto, max_numero=16):
        frags.append(Fragmento(
            id=f"fip-{n:02d}", etiqueta=f"FIP, art. {n}",
            documento=DOCUMENTOS["fip"], apartado=f"Artículo {n}", texto=cuerpo))
    return frags


def fragmentar_unesco(texto: str) -> list[Fragmento]:
    frags = []
    for n, cuerpo in dividir_numerados(texto, max_numero=200):
        if len(cuerpo.split()) < 8:  # títulos sueltos o restos de índice
            continue
        frags.append(Fragmento(
            id=f"unesco-{n:03d}", etiqueta=f"UNESCO, párr. {n}",
            documento=DOCUMENTOS["unesco"], apartado=f"Párrafo {n}", texto=cuerpo))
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


def fragmentar_generico(texto: str, nombre: str) -> list[Fragmento]:
    base = Path(nombre).stem
    return [Fragmento(id=f"{base}-{i:03d}", etiqueta=f"{base}, parte {i}",
                      documento=base, apartado=f"Parte {i}", texto=t)
            for i, t in enumerate(ventanas(texto), start=1)]


def fragmentar(texto: str, nombre_archivo: str) -> list[Fragmento]:
    tipo = tipo_documento(nombre_archivo)
    if tipo == "fip":
        frags = fragmentar_fip(texto)
    elif tipo == "spj":
        frags = fragmentar_spj(texto)
    elif tipo == "unesco":
        frags = fragmentar_unesco(texto)
    else:
        frags = []
    # Si el formato esperado no se reconoce, se usa la división genérica
    return frags or fragmentar_generico(texto, nombre_archivo)


def cargar_fuentes(carpeta: Path) -> list[Fragmento]:
    """Lee todos los PDF de la carpeta y devuelve sus fragmentos."""
    fragmentos: list[Fragmento] = []
    for ruta in sorted(carpeta.glob("*.pdf")):
        fragmentos.extend(fragmentar(extraer_texto(ruta), ruta.name))
    return fragmentos


if __name__ == "__main__":
    import sys
    from ethicai.config import CARPETA_FUENTES

    carpeta = Path(sys.argv[1]) if len(sys.argv) > 1 else CARPETA_FUENTES
    frags = cargar_fuentes(carpeta)
    for f in frags:
        print(f"[{f.etiqueta}] {f.texto[:90]}...")
    print(f"\nTotal: {len(frags)} fragmentos")
