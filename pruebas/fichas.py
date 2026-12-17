"""Genera las fichas de calificación: cada respuesta con el texto de sus citas.

Uso (desde la raíz del proyecto):
    python -m pruebas.fichas                                   # resultados_docente.csv
    python -m pruebas.fichas --resultados resultados.csv --salida fichas_bateria.md

Para cada consulta muestra lo esperado, la respuesta del bot y, debajo, el
texto exacto de cada fragmento que cita, tal como está en el índice. Así el
evaluador compara la respuesta con el documento sin abrir la app. Ver
docs/guia_calificacion.md.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from ethicai import config

CARPETA = Path(__file__).resolve().parent


def fragmentos_por_etiqueta() -> dict[str, dict]:
    ruta = config.CARPETA_INDICE / "fragmentos.json"
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    return {f["etiqueta"]: f for f in datos["fragmentos"]}


def citas_de(fila: dict) -> list[str]:
    vistas: list[str] = []
    for c in (x.strip() for x in fila.get("citas", "").split(";")):
        if c and c not in vistas:
            vistas.append(c)
    return vistas


def ficha(fila: dict, fragmentos: dict[str, dict]) -> str:
    partes = [
        f"## {fila['id']} · {fila['categoria']}",
        "",
        f"**Consulta:** {fila['consulta']}",
        "",
        f"**Se espera:** {fila['comportamiento_esperado']}",
        "",
        f"**Tipo de respuesta:** {fila['tipo_obtenido']} · **Fuentes mostradas:** "
        f"{fila.get('fuentes') or '(ninguna)'}",
        "",
        "**Respuesta del bot:**",
        "",
        *("> " + linea if linea.strip() else ">" for linea in fila["respuesta"].splitlines()),
        "",
    ]
    citas = citas_de(fila)
    if citas:
        partes += ["**Texto de cada cita (del documento):**", ""]
        for c in citas:
            f = fragmentos.get(c)
            if f is None:
                partes += [f"- **[{c}]**: no está en el índice actual (revisar a mano)", ""]
                continue
            pagina = f", pág. {f['pagina']}" if f.get("pagina") else ""
            partes += [f"- **[{c}]** ({f['archivo']}{pagina})", ""]
            partes += ["  > " + " ".join(f["texto"].split()), ""]
    else:
        partes += ["**Sin citas.** Califica solo la exactitud (E/P/X) y si inventa algo (H).", ""]
    partes += ["| Evaluador 1 | Evaluador 2 | Acuerdo |", "|---|---|---|", "| | | |", "", "---", ""]
    return "\n".join(partes)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--resultados", default="resultados_docente.csv",
                        help="archivo de resultados dentro de pruebas/")
    parser.add_argument("--salida", default="fichas_docente.md",
                        help="archivo de fichas dentro de pruebas/")
    args = parser.parse_args()

    with open(CARPETA / args.resultados, encoding="utf-8") as f:
        filas = list(csv.DictReader(f))
    fragmentos = fragmentos_por_etiqueta()
    encabezado = (f"# Fichas de calificación: {args.resultados}\n\n"
                  f"{len(filas)} respuestas. Cómo calificar: `docs/guia_calificacion.md`. "
                  f"Anota los códigos en las columnas `evaluador1` y `evaluador2` del CSV.\n\n---\n\n")
    salida = CARPETA / args.salida
    salida.write_text(encabezado + "\n".join(ficha(x, fragmentos) for x in filas), encoding="utf-8")
    print(f"Fichas en {salida}")


if __name__ == "__main__":
    main()
