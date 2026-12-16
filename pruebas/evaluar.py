"""Ejecuta las consultas de prueba contra el bot real y guarda los resultados.

Uso (desde la raíz del proyecto, con GEMINI_API_KEY configurada):
    python -m pruebas.evaluar                                # todas
    python -m pruebas.evaluar --categorias multiturno,comparacion --salida resultados_extra.csv
    python -m pruebas.evaluar --consultas preguntas_docente.csv --salida resultados_docente.csv

Genera pruebas/resultados.csv (o el archivo de --salida) con la respuesta de
cada consulta y columnas vacías para que dos evaluadores califiquen con la
rúbrica.

Las consultas de la categoría "multiturno" se agrupan por el prefijo de su id
(M1-1, M1-2, M1-3 forman una conversación): cada turno recibe el historial y
el caso de los anteriores, igual que en la app.
"""

import argparse
import csv
import time
from pathlib import Path

from ethicai import config
from ethicai.citas import citas_usadas
from ethicai.indice import Indice
from ethicai.llm import ClienteGemini
from ethicai.orquestador import Asistente

CARPETA = Path(__file__).resolve().parent
PAUSA = 4  # segundos entre consultas, para respetar la cuota gratuita


def secuencia(id_consulta: str) -> str:
    """"M1-2" -> "M1"; las consultas sueltas no tienen secuencia ("")."""
    return id_consulta.rsplit("-", 1)[0] if "-" in id_consulta else ""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--categorias", default="",
                        help="solo estas categorías, separadas por comas")
    parser.add_argument("--salida", default="resultados.csv",
                        help="archivo de resultados dentro de pruebas/")
    parser.add_argument("--ids", default="", help="solo estas consultas (P01,P06...)")
    parser.add_argument("--consultas", default="consultas_prueba.csv",
                        help="archivo de consultas dentro de pruebas/")
    args = parser.parse_args()
    categorias = {c.strip() for c in args.categorias.split(",") if c.strip()}

    cliente = ClienteGemini()
    indice = Indice.construir(config.CARPETA_FUENTES, config.CARPETA_INDICE, cliente)
    asistente = Asistente(cliente, indice)

    with open(CARPETA / args.consultas, encoding="utf-8") as f:
        consultas = [c for c in csv.DictReader(f)
                     if (not categorias or c["categoria"] in categorias)
                     and (not args.ids or c["id"] in args.ids.split(","))]

    filas = []
    actual = ""                     # secuencia multiturno en curso
    historial: list[dict] = []
    caso_pendiente = caso_actual = None
    for c in consultas:
        sec = secuencia(c["id"])
        if not sec or sec != actual:  # conversación nueva
            actual, historial, caso_pendiente, caso_actual = sec, [], None, None
        inicio = time.perf_counter()
        try:
            r = asistente.procesar(c["consulta"], historial, caso_pendiente,
                                   caso_actual=caso_actual)
            # Mismo estado que guarda la app después de cada respuesta
            historial += [{"role": "user", "content": c["consulta"]},
                          {"role": "assistant", "content": r.texto}]
            caso_pendiente = r.caso if r.tipo == "aclaracion" else None
            if r.tipo == "analisis":
                caso_actual = r.caso
            elif r.tipo == "sin_respaldo":
                caso_actual = None
            tipo, texto = r.tipo, r.texto
            citas = "; ".join(citas_usadas(r.texto))
            eliminadas = "; ".join(r.citas_eliminadas)
            similitud = (f"{max(x.similitud for x in r.fragmentos):.3f}"
                         if r.fragmentos else "")
        except Exception as e:  # se registra el error y se continúa
            tipo, texto, citas, eliminadas, similitud = "error", str(e), "", "", ""
        segundos = time.perf_counter() - inicio
        fuentes = "; ".join(x.fragmento.etiqueta for x in r.fragmentos) if tipo != "error" else ""
        filas.append({**c, "tipo_obtenido": tipo, "segundos": f"{segundos:.1f}",
                      "fuentes": fuentes,
                      "similitud_max": similitud, "citas": citas,
                      "citas_eliminadas": eliminadas, "respuesta": texto,
                      "evaluador1": "", "evaluador2": "", "observaciones": ""})
        print(f"{c['id']}: {tipo} ({segundos:.1f} s)")
        time.sleep(PAUSA)

    salida = CARPETA / args.salida
    with open(salida, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0].keys()))
        w.writeheader()
        w.writerows(filas)

    # Resumen rápido
    total = len(filas)
    fuera = [x for x in filas if x["categoria"] == "fuera_dominio"]
    ok_fuera = sum(x["tipo_obtenido"] == "fuera_alcance" for x in fuera)
    con_cita = sum(bool(x["citas"]) for x in filas if x["tipo_obtenido"] == "analisis")
    analisis = sum(x["tipo_obtenido"] == "analisis" for x in filas)
    inventadas = sum(bool(x["citas_eliminadas"]) for x in filas)
    tiempos = [float(x["segundos"]) for x in filas]
    print(f"\nConsultas: {total}")
    print(f"Tiempo medio: {sum(tiempos) / total:.1f} s (máximo {max(tiempos):.1f} s)")
    print(f"Fuera de dominio rechazadas: {ok_fuera}/{len(fuera)}")
    print(f"Análisis con al menos una cita válida: {con_cita}/{analisis}")
    print(f"Respuestas con citas inventadas eliminadas: {inventadas}")
    print(f"Resultados en {salida}")


if __name__ == "__main__":
    main()
