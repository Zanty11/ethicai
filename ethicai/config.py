"""Configuración central de EthicAI.

Los valores se pueden sobrescribir con variables de entorno o con
st.secrets en Streamlit Cloud (ver .streamlit/secrets.toml.example).
"""

import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CARPETA_FUENTES = RAIZ / "data" / "fuentes"
CARPETA_INDICE = RAIZ / "data" / "indice"


def _leer(nombre: str, por_defecto: str) -> str:
    """Lee un parámetro desde st.secrets o variables de entorno."""
    try:
        import streamlit as st

        if nombre in st.secrets:
            return str(st.secrets[nombre])
    except Exception:
        pass
    return os.environ.get(nombre, por_defecto)


def api_key() -> str:
    return _leer("GEMINI_API_KEY", "")


# Modelos de Google AI Studio (capa gratuita). Si Google retira un modelo,
# basta con cambiar el nombre aquí o en los secrets.
# Redacta Flash-Lite: gemini-3.5-flash casi nunca responde a tiempo en la capa
# gratuita y, puesto el primero, retrasaba unos 5 s la respuesta que abría cada
# tanda (informe, E32). Queda como último respaldo.
MODELO_CHAT = _leer("ETHICAI_MODELO_CHAT", "gemini-3.5-flash-lite")
# Embeddings de la búsqueda: un modelo local ("local:..."), que corre dentro de
# la app sin cuota (ver ethicai/vectores.py), o uno de Gemini
# ("gemini-embedding-001"). Cambiarlo obliga a recalcular todo el índice.
MODELO_EMBEDDINGS = _leer("ETHICAI_MODELO_EMBEDDINGS",
                          "local:sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")

# La clasificación de cada mensaje es una tarea sencilla: basta un modelo
# ligero. Gemini solo clasifica si Groq no responde (ver CLASIFICAR_CON_EXTERNO).
MODELO_CLASIFICADOR = _leer("ETHICAI_MODELO_CLASIFICADOR", "gemini-3.5-flash-lite")

# Si un modelo agota su cuota o no responde a tiempo, se prueba con estos, en orden.
MODELOS_RESPALDO = [m.strip() for m in _leer(
    "ETHICAI_MODELOS_RESPALDO", "gemini-3.1-flash-lite,gemini-3.5-flash").split(",") if m.strip()]

# Recuperación
TOP_K = int(_leer("ETHICAI_TOP_K", "6"))
# Similitud de coseno mínima del mejor fragmento para considerar que hay
# respaldo documental. Se calibra con las consultas de prueba y depende del
# modelo: el local da valores más bajos. Con él, las consultas de la batería
# dentro del dominio quedaron en 0,38 a 0,86 y las de fuera en 0,18 a 0,46
# (estas las descarta antes el clasificador); con Gemini, 0,66 o más.
UMBRAL_SIMILITUD = float(_leer("ETHICAI_UMBRAL", "0.35" if MODELO_EMBEDDINGS.startswith("local:") else "0.60"))
# Diversidad: un documento aporta como máximo MAX_POR_DOCUMENTO fragmentos
# si otros documentos tienen fragmentos a menos de MARGEN_DIVERSIDAD del
# mejor. Sin esto, las pautas casi iguales de la SPJ ocupaban todos los
# puestos y dejaban fuera artículos de la FIP que tratan lo mismo.
# 0 desactiva el límite.
MAX_POR_DOCUMENTO = int(_leer("ETHICAI_MAX_POR_DOCUMENTO", "2"))
MARGEN_DIVERSIDAD = float(_leer("ETHICAI_MARGEN_DIVERSIDAD", "0.08"))

# Generación
TEMPERATURA = float(_leer("ETHICAI_TEMPERATURA", "0.3"))
TURNOS_HISTORIAL = 10  # mensajes previos que se envían como contexto
# Nivel de razonamiento interno del modelo (minimal, low, medium, high).
# Con el nivel por defecto, gemini-3.5-flash dedicaba de 6 a 17 s a "pensar"
# antes de escribir la primera palabra; "low" lo reduce mucho.
NIVEL_RAZONAMIENTO = _leer("ETHICAI_RAZONAMIENTO", "low").strip().lower()
# Segundos máximos de espera por una respuesta (o por el primer trozo).
# La capa gratuita a veces tarda minutos; pasado este tiempo se usa el
# siguiente modelo de MODELOS_RESPALDO.
TIEMPO_MAXIMO = float(_leer("ETHICAI_TIEMPO_MAXIMO", "12"))
# Espera para el primer modelo cuando hay otros de respaldo: en la batería
# de pruebas, esperar los 12 s completos a un modelo saturado llevó varias
# respuestas por encima de 15 s. Con el último modelo se espera TIEMPO_MAXIMO.
# Gemini rechaza (400 INVALID_ARGUMENT) cualquier espera menor de 10 s.
ESPERA_MINIMA_GEMINI = 10.0
TIEMPO_PRIMER_INTENTO = max(ESPERA_MINIMA_GEMINI,
                            float(_leer("ETHICAI_TIEMPO_PRIMER_INTENTO", "10")))
# Relevo: si el primer modelo no empieza a escribir en estos segundos, se
# lanza en paralelo el siguiente y se usa el que responda antes (0 = sin
# relevo). Así el usuario no espera los 10 s mínimos de Gemini a un modelo
# saturado antes de probar otro.
RELEVO_SEGUNDOS = float(_leer("ETHICAI_RELEVO_SEGUNDOS", "5"))
# Minutos que se deja de usar un modelo que no respondió a tiempo. Con pausas
# cortas, cada pocas preguntas el usuario volvía a esperar TIEMPO_MAXIMO
# segundos antes de pasar al modelo de respaldo.
PAUSA_MODELO_LENTO = float(_leer("ETHICAI_PAUSA_LENTO", "15")) * 60

# Fecha de la última actualización de la base de conocimiento (se muestra en
# "Acerca de y privacidad"); cámbiala al agregar o reemplazar documentos.
FECHA_CORPUS = _leer("ETHICAI_FECHA_CORPUS", "2026-12-15")

# Largo máximo de un mensaje del usuario (el cuadro de texto no deja escribir más)
MAX_CARACTERES = int(_leer("ETHICAI_MAX_CARACTERES", "2000"))

# Documentos adjuntos (PDF o texto): tamaño del archivo, páginas que se leen
# y largo máximo del texto que se agrega a la consulta
MAX_MB_DOCUMENTO = int(_leer("ETHICAI_MAX_MB_DOCUMENTO", "5"))
MAX_PAGINAS_DOCUMENTO = int(_leer("ETHICAI_MAX_PAGINAS_DOCUMENTO", "30"))
MAX_CARACTERES_DOCUMENTO = int(_leer("ETHICAI_MAX_CARACTERES_DOCUMENTO", "8000"))

# Proveedor externo (opcional). Redacta si Gemini no puede responder: cuotas
# agotadas, servicio saturado o caído, o cortes de red. Además, por defecto
# clasifica cada mensaje (ETHICAI_CLASIFICADOR=externo), para que Gemini solo
# gaste una llamada por mensaje; si el externo falla, clasifica Gemini.
# Sirve cualquier API compatible con OpenAI (/chat/completions); por defecto,
# Groq. Sin clave, no se usa y ningún mensaje sale hacia otro proveedor.
# Los embeddings no usan ningún proveedor: los calcula el modelo local.


def externo_api_key() -> str:
    return _leer("ETHICAI_EXTERNO_API_KEY", "")


EXTERNO_NOMBRE = _leer("ETHICAI_EXTERNO_NOMBRE", "Groq")
EXTERNO_URL = _leer("ETHICAI_EXTERNO_URL", "https://api.groq.com/openai/v1").rstrip("/")
EXTERNO_MODELO = _leer("ETHICAI_EXTERNO_MODELO", "openai/gpt-oss-120b")
# reasoning_effort del modelo (low, medium, high); vacío si el proveedor no lo admite
EXTERNO_RAZONAMIENTO = _leer("ETHICAI_EXTERNO_RAZONAMIENTO", "low").strip().lower()
# Segundos de espera: es el último recurso, así que se le da más margen
EXTERNO_TIEMPO_MAXIMO = float(_leer("ETHICAI_EXTERNO_TIEMPO_MAXIMO", "30"))
# Quién clasifica los mensajes: externo (con Gemini de respaldo) o gemini
CLASIFICAR_CON_EXTERNO = _leer("ETHICAI_CLASIFICADOR", "externo").strip().lower() == "externo"
# Al clasificar se espera menos: si tarda, se pasa a Gemini
EXTERNO_TIEMPO_CLASIFICAR = float(_leer("ETHICAI_EXTERNO_TIEMPO_CLASIFICAR", "10"))
# Límite por minuto del proveedor externo (Groq gratis: 8000 tokens por
# minuto, unos dos análisis): si pide esperar hasta estos segundos, se espera
# y se reintenta una vez; si no alcanza, se usa EXTERNO_MODELO_ALTERNO, que
# tiene su propio límite (vacío = sin alterno).
EXTERNO_ESPERA_LIMITE = float(_leer("ETHICAI_EXTERNO_ESPERA_LIMITE", "8"))
EXTERNO_MODELO_ALTERNO = _leer("ETHICAI_EXTERNO_MODELO_ALTERNO", "openai/gpt-oss-20b").strip()
# Mensajes de voz: los transcribe primero Whisper en el proveedor externo
# (no gasta cuota de Gemini); si falla o no hay clave, Gemini
EXTERNO_MODELO_AUDIO = _leer("ETHICAI_EXTERNO_MODELO_AUDIO", "whisper-large-v3-turbo")
MAX_SEGUNDOS_AUDIO = int(_leer("ETHICAI_MAX_SEGUNDOS_AUDIO", "180"))

# Respuestas guardadas para preguntas repetidas al inicio de una conversación
# (misma pregunta y mismo idioma): no gastan llamadas. 0 lo desactiva.
MEMORIA_RESPUESTAS = int(_leer("ETHICAI_MEMORIA_RESPUESTAS", "200"))
