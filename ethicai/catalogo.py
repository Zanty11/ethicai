"""Catálogo de la base de conocimiento: una ficha por documento.

Las fichas viven en data/fuentes/catalogo.json, con el nombre del PDF como
clave. Para agregar un documento basta con copiar el PDF en esa carpeta y
añadir su ficha; no hace falta tocar el código. Un PDF sin ficha se usa
igual, con el nombre del archivo como sigla.
"""

from __future__ import annotations

import json
from pathlib import Path

ARCHIVO = "catalogo.json"
CAMPOS = ("sigla", "nombre", "organismo", "ambito", "tipo", "anio", "idioma", "url")


def cargar(carpeta: Path) -> dict[str, dict]:
    """{nombre del PDF: ficha}. Si el catálogo falta o está mal escrito, {}."""
    ruta = Path(carpeta) / ARCHIVO
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return {archivo: {c: ficha.get(c) for c in CAMPOS}
            for archivo, ficha in datos.items()
            if not archivo.startswith("_") and isinstance(ficha, dict)}


def ficha_de(catalogo: dict[str, dict], archivo: str) -> dict:
    """Ficha de un PDF, con valores por defecto si no está en el catálogo."""
    ficha = dict(catalogo.get(archivo) or {})
    ficha["sigla"] = ficha.get("sigla") or Path(archivo).stem
    ficha["nombre"] = ficha.get("nombre") or Path(archivo).stem
    return ficha


def nombre_completo(ficha: dict) -> str:
    """"Código de ética de X (X, 2020)", como se muestra en la interfaz."""
    extra = ", ".join(str(v) for v in (ficha.get("sigla"), ficha.get("anio")) if v)
    nombre = ficha.get("nombre") or ficha.get("sigla") or ""
    if extra and extra not in nombre:
        return f"{nombre} ({extra})"
    return nombre


def descripcion(ficha: dict) -> str:
    """"Código deontológico · Estados Unidos · 2026" (lo que haya en la ficha)."""
    return " · ".join(str(ficha[c]) for c in ("tipo", "ambito", "anio") if ficha.get(c))
