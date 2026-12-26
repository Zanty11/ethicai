"""Calcula la satisfacción (SUS) y las tareas completadas de la prueba con usuarios.

Uso (desde la raíz del proyecto):
    python -m pruebas.sus                       # pruebas/respuestas_sus.csv
    python -m pruebas.sus --respuestas otro.csv

Cada fila es una persona: tareas t1 a t4 ("si" o "no") y respuestas p1 a p10
(de 1, muy en desacuerdo, a 5, muy de acuerdo). Ver docs/prueba_usuarios.md.
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

CARPETA = Path(__file__).resolve().parent
TAREAS = {"t1": "analizar un caso", "t2": "ver la fuente de una cita",
          "t3": "pedir otra perspectiva", "t4": "guardar en PDF"}


def puntaje(respuestas: list[int]) -> float:
    """SUS de una persona, de 0 a 100 (Brooke, 1996).

    Las impares son frases positivas (valor - 1) y las pares, negativas
    (5 - valor). La suma se multiplica por 2,5.
    """
    if len(respuestas) != 10 or any(r not in range(1, 6) for r in respuestas):
        raise ValueError("se necesitan 10 respuestas de 1 a 5")
    return 2.5 * sum(r - 1 if i % 2 == 0 else 5 - r for i, r in enumerate(respuestas))


def nivel(media: float) -> str:
    """Nivel del criterio 4.4 de la rúbrica."""
    if media >= 80:
        return "Excelente"
    if media >= 68:
        return "Satisfactorio"
    return "En desarrollo" if media >= 51 else "Insuficiente"


def leer(filas: list[dict[str, str]]) -> tuple[dict[str, float], list[str]]:
    """({participante: SUS}, avisos de las filas que no se pueden calcular)."""
    puntajes, avisos = {}, []
    for n, fila in enumerate(filas, 2):
        quien = (fila.get("participante") or "").strip() or f"fila {n}"
        try:
            valor = puntaje([int(fila.get(f"p{i}") or "") for i in range(1, 11)])
        except ValueError:
            avisos.append(f"{quien}: faltan respuestas o hay valores que no van de 1 a 5")
            continue
        if quien in puntajes:
            avisos.append(f"{quien}: está repetido; solo cuenta la primera fila")
            continue
        puntajes[quien] = valor
    return puntajes, avisos


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--respuestas", default="respuestas_sus.csv",
                        help="archivo de respuestas dentro de pruebas/")
    args = parser.parse_args()
    # Excel en español guarda los CSV con punto y coma
    texto = (CARPETA / args.respuestas).read_text(encoding="utf-8-sig")
    separador = ";" if ";" in texto.split("\n", 1)[0] else ","
    filas = [f for f in csv.DictReader(texto.splitlines(), delimiter=separador)
             if any((v or "").strip() for v in f.values() if not isinstance(v, list))]
    if not filas:
        print("Todavía no hay respuestas en", args.respuestas)
        return

    puntajes, avisos = leer(filas)
    for quien, valor in puntajes.items():
        print(f"  {quien}: {valor:.1f}")
    if puntajes:
        media = sum(puntajes.values()) / len(puntajes)
        print(f"SUS medio: {media:.1f} con {len(puntajes)} personas "
              f"(criterio 4.4: {nivel(media)})")
    print("Tareas completadas sin ayuda:")
    for clave, nombre in TAREAS.items():
        dadas = [(f.get(clave) or "").strip().lower() for f in filas]
        dadas = [d for d in dadas if d]
        print(f"  {nombre}: {sum(d in ('si', 'sí') for d in dadas)}/{len(dadas)}")
    for aviso in avisos:
        print("Aviso:", aviso)


if __name__ == "__main__":
    main()
