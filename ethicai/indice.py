"""Índice vectorial: almacena los fragmentos y busca los más similares.

La base de conocimiento es pequeña (unos pocos cientos de fragmentos),
así que basta con una matriz de NumPy y similitud de coseno. El índice
se guarda en disco y solo se recalcula si cambian los PDF.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from ethicai.ingesta import Fragmento, cargar_fuentes


@dataclass
class Resultado:
    fragmento: Fragmento
    similitud: float


def huella_fuentes(carpeta: Path) -> str:
    """Hash del contenido de los PDF, para detectar cambios."""
    h = hashlib.sha256()
    for ruta in sorted(carpeta.glob("*.pdf")):
        h.update(ruta.name.encode())
        h.update(ruta.read_bytes())
    return h.hexdigest()[:16]


def _normalizar(m: np.ndarray) -> np.ndarray:
    normas = np.linalg.norm(m, axis=-1, keepdims=True)
    return m / np.where(normas == 0, 1, normas)


class Indice:
    def __init__(self, fragmentos: list[Fragmento], vectores: np.ndarray):
        self.fragmentos = fragmentos
        self.vectores = _normalizar(np.asarray(vectores, dtype=np.float32))

    # -- Construcción y persistencia ------------------------------------
    @classmethod
    def construir(cls, carpeta_fuentes: Path, carpeta_indice: Path, cliente) -> "Indice":
        """Carga el índice guardado o lo construye si las fuentes cambiaron."""
        huella = huella_fuentes(carpeta_fuentes)
        meta_ruta = carpeta_indice / "fragmentos.json"
        vec_ruta = carpeta_indice / "vectores.npy"

        if meta_ruta.exists() and vec_ruta.exists():
            meta = json.loads(meta_ruta.read_text(encoding="utf-8"))
            if meta.get("huella") == huella:
                frags = [Fragmento(**f) for f in meta["fragmentos"]]
                return cls(frags, np.load(vec_ruta))

        frags = cargar_fuentes(carpeta_fuentes)
        if not frags:
            raise FileNotFoundError(f"No hay PDF en {carpeta_fuentes}")
        # Se antepone la etiqueta para que el vector incluya el contexto
        textos = [f"{f.documento}. {f.apartado}. {f.texto}" for f in frags]
        vectores = np.array(cliente.embeddings(textos, "RETRIEVAL_DOCUMENT"), dtype=np.float32)

        carpeta_indice.mkdir(parents=True, exist_ok=True)
        np.save(vec_ruta, vectores)
        meta_ruta.write_text(json.dumps(
            {"huella": huella, "fragmentos": [f.a_dict() for f in frags]},
            ensure_ascii=False, indent=1), encoding="utf-8")
        return cls(frags, vectores)

    # -- Búsqueda ---------------------------------------------------------
    def buscar(self, vector_consulta, k: int = 4) -> list[Resultado]:
        q = _normalizar(np.asarray(vector_consulta, dtype=np.float32).reshape(1, -1))
        similitudes = (self.vectores @ q.T).ravel()
        orden = np.argsort(-similitudes)[:k]
        return [Resultado(self.fragmentos[i], float(similitudes[i])) for i in orden]

    def resumen(self) -> dict[str, int]:
        """Número de fragmentos por documento."""
        conteo: dict[str, int] = {}
        for f in self.fragmentos:
            conteo[f.documento] = conteo.get(f.documento, 0) + 1
        return conteo
