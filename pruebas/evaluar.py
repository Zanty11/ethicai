"""Ejecuta las 40 consultas de prueba contra el bot real y guarda los resultados.

Uso (desde la raíz del proyecto, con GEMINI_API_KEY configurada):
    python -m pruebas.evaluar

Genera pruebas/resultados.csv con la respuesta de cada consulta y
columnas vacías para que dos evaluadores califiquen con la rúbrica.
"""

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


def main() -> None:
    cliente = ClienteGemini()
    indice = Indice.construir(config.CARPETA_FUENTES, config.CARPETA_INDICE, cliente)
    asistente = Asistente(cliente, indice)

    with open(CARPETA / "consultas_prueba.csv", encoding="utf-8") as f:
        consultas = list(csv.DictReader(f))

    filas = []
    for c in consultas:
        inicio = time.perf_counter()
        try:
            r = asistente.procesar(c["consulta"], [])
            tipo, texto = r.tipo, r.texto
            citas = "; ".join(citas_usadas(r.texto))
            eliminadas = "; ".join(r.citas_eliminadas)
            similitud = f"{r.fragmentos[0].similitud:.3f}" if r.fragmentos else ""
        except Exception as e:  # se registra el error y se continúa
            tipo, texto, citas, eliminadas, similitud = "error", str(e), "", "", ""
        segundos = time.perf_counter() - inicio
        filas.append({**c, "tipo_obtenido": tipo, "segundos": f"{segundos:.1f}",
                      "similitud_max": similitud, "citas": citas,
                      "citas_eliminadas": eliminadas, "respuesta": texto,
                      "evaluador1": "", "evaluador2": "", "observaciones": ""})
        print(f"{c['id']}: {tipo} ({segundos:.1f} s)")
        time.sleep(PAUSA)

    salida = CARPETA / "resultados.csv"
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
    print(f"\nConsultas: {total}")
    print(f"Fuera de dominio rechazadas: {ok_fuera}/{len(fuera)}")
    print(f"Análisis con al menos una cita válida: {con_cita}/{analisis}")
    print(f"Respuestas con citas inventadas eliminadas: {inventadas}")
    print(f"Resultados en {salida}")


if __name__ == "__main__":
    main()
