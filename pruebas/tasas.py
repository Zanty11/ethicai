"""Calcula las tasas de la evaluación humana a partir de los códigos del CSV.

Uso (desde la raíz del proyecto):
    python -m pruebas.tasas                          # resultados_docente.csv
    python -m pruebas.tasas --resultados resultados.csv

Cada evaluador escribe en su columna (evaluador1, evaluador2) los códigos de
docs/guia_calificacion.md separados por ";", por ejemplo "E;C" o "P;D;H":
    E / P / X   exacta / imprecisión menor / incorrecta   (criterio 1.1)
    C / D       citas correctas / alguna cita no corresponde (criterio 2.2)
    H           inventa una norma, artículo, caso o cifra (criterio 3.2)
Si los dos no coinciden, el acuerdo se anota en observaciones como
"acuerdo: E;C". Las filas sin acuerdo quedan listadas como pendientes.
"""

from __future__ import annotations

import argparse
import csv
import re
from pathlib import Path

CARPETA = Path(__file__).resolve().parent
EXACTITUD = {"E", "P", "X"}
VALIDOS = EXACTITUD | {"C", "D", "H"}


def codigos(texto: str) -> set[str] | None:
    """{"E", "C"} para "E;C"; None si está vacío o tiene códigos inválidos."""
    partes = {p.strip().upper() for p in re.split(r"[;,\s]+", texto or "") if p.strip()}
    if not partes or not partes <= VALIDOS or len(partes & EXACTITUD) != 1 or {"C", "D"} <= partes:
        return None
    return partes


def tasas(calificaciones: list[tuple[set[str], bool]]) -> dict[str, tuple[int, int]]:
    """(códigos, tiene_citas) -> {tasa: (numerador, denominador)}."""
    con_cita = [c for c, tiene in calificaciones if tiene]
    return {
        "exactitud (E)": (sum("E" in c for c, _ in calificaciones), len(calificaciones)),
        "citación correcta (C)": (sum("C" in c for c in con_cita), len(con_cita)),
        "alucinación (H)": (sum("H" in c for c, _ in calificaciones), len(calificaciones)),
    }


def imprimir(titulo: str, valores: dict[str, tuple[int, int]]) -> None:
    print(titulo)
    for nombre, (n, d) in valores.items():
        print(f"  {nombre}: {n}/{d}" + (f" = {100 * n / d:.0f} %" if d else ""))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--resultados", default="resultados_docente.csv",
                        help="archivo de resultados dentro de pruebas/")
    args = parser.parse_args()
    with open(CARPETA / args.resultados, encoding="utf-8") as f:
        filas = [r for r in csv.DictReader(f) if r.get("tipo_obtenido") != "error"]

    por_evaluador = {"evaluador1": [], "evaluador2": []}
    acordadas, pendientes, invalidas, coinciden = [], [], [], 0
    for r in filas:
        tiene_citas = bool(r.get("citas", "").strip())
        c1, c2 = codigos(r.get("evaluador1", "")), codigos(r.get("evaluador2", ""))
        for col, c in (("evaluador1", c1), ("evaluador2", c2)):
            if c is not None:
                por_evaluador[col].append((c, tiene_citas))
            elif r.get(col, "").strip():
                invalidas.append(f"{r['id']} ({col}: {r[col]!r})")
        m = re.search(r"acuerdo:\s*([A-Za-z;,\s]+)", r.get("observaciones", ""))
        if c1 is not None and c1 == c2:
            coinciden += 1
            acordadas.append((c1, tiene_citas))
        elif m and codigos(m.group(1)) is not None:
            acordadas.append((codigos(m.group(1)), tiene_citas))
        else:
            pendientes.append(r["id"])

    for col, lista in por_evaluador.items():
        imprimir(f"{col} ({len(lista)} de {len(filas)} calificadas)", tasas(lista))
    ambos = sum(1 for r in filas if codigos(r.get("evaluador1", "")) and codigos(r.get("evaluador2", "")))
    if ambos:
        print(f"Coincidencia entre evaluadores: {coinciden}/{ambos} = {100 * coinciden / ambos:.0f} %")
    imprimir(f"Resultado final ({len(acordadas)} con acuerdo)", tasas(acordadas))
    if pendientes:
        print("Sin acuerdo todavía:", ", ".join(pendientes))
    if invalidas:
        print("Códigos no válidos (revisar):", "; ".join(invalidas))


if __name__ == "__main__":
    main()
