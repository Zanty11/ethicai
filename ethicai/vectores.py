"""Embeddings locales: convierten textos en vectores sin llamar a una API.

La búsqueda necesita convertir en vectores cada fragmento (una vez, al
construir el índice) y cada consulta. Con la API de Gemini, la capa gratuita
admite unos 1.000 textos al día: no alcanzaba para el corpus completo y, una
vez agotada, la app no podía buscar. Un modelo multilingüe pequeño (~220 MB,
fastembed sobre ONNX, sin PyTorch) corre dentro de la propia app, también en
Streamlit Cloud, sin cuota ni clave. Gemini y Groq siguen redactando.

El modelo lee como máximo 128 tokens (~90 palabras) por texto; los fragmentos
llegan a 250 palabras. Por eso cada fragmento se convierte en trozos de 60
palabras, cada uno con su vector, y el índice puntúa el fragmento con su
trozo más parecido a la consulta (ver Indice.buscar): así cuenta todo el
artículo y no solo su comienzo. Las consultas son cortas y van enteras.
"""

from __future__ import annotations

PREFIJO = "local:"
PALABRAS_POR_TROZO = 60


def es_local(modelo: str) -> bool:
    return modelo.startswith(PREFIJO)


def _modelo(nombre: str):
    """Modelo cargado una sola vez por proceso.

    No se guarda en este módulo: app.py vuelve a importar ethicai/ cuando su
    código cambia (cada push en Streamlit Cloud), y una caché aquí se perdía
    con el módulo viejo, así que cada push cargaba otra copia del modelo
    (cientos de MB) hasta pasar el límite de memoria del servidor. Un módulo
    aparte en sys.modules sobrevive a esas recargas.
    """
    import sys
    import types
    cache = sys.modules.setdefault("_ethicai_modelos", types.ModuleType("_ethicai_modelos"))
    modelos = cache.__dict__.setdefault("modelos", {})
    if nombre not in modelos:
        # Se importa aquí: solo hace falta si se usan embeddings locales. La
        # primera vez descarga el modelo (en Streamlit Cloud, al despertar la app)
        from fastembed import TextEmbedding
        modelos[nombre] = TextEmbedding(nombre)
    return modelos[nombre]


def trozos(texto: str, palabras: int = PALABRAS_POR_TROZO) -> list[str]:
    """Divide un texto en trozos de `palabras` palabras; el último, si queda
    muy corto (menos de un tercio), se une al anterior."""
    tokens = texto.split()
    partes = [tokens[i:i + palabras] for i in range(0, len(tokens), palabras)] or [[]]
    if len(partes) > 1 and len(partes[-1]) < palabras // 3:
        ultimo = partes.pop()
        partes[-1] += ultimo
    return [" ".join(p) for p in partes]


def partes_para_vector(texto: str, modelo: str) -> list[str]:
    """Textos que se convierten en vectores para un fragmento: trozos con el
    modelo local; el texto entero con Gemini, que lee hasta 2.048 tokens."""
    return trozos(texto) if es_local(modelo) else [texto]


def embeddings(textos: list[str], tipo: str, modelo: str) -> list[list[float]]:
    """Vectores de `textos` con el modelo local `modelo` ("local:nombre").
    El modelo no distingue fragmentos de consultas: `tipo` no cambia nada."""
    m = _modelo(modelo[len(PREFIJO):] if es_local(modelo) else modelo)
    return [v.tolist() for v in m.embed(textos, batch_size=64)]
