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

from ethicai import catalogo, citas
from ethicai.ingesta import Fragmento, cargar_fuentes


@dataclass
class Resultado:
    fragmento: Fragmento
    similitud: float


# Sube este número cuando cambie cómo se fragmentan o describen los documentos:
# el índice se rehace, pero reutiliza los vectores de los textos que no cambiaron.
VERSION_INDICE = 3  # 3: formato brasileño de artículos, encabezados repetidos y vetados


def huella_fuentes(carpeta: Path) -> str:
    """Hash del contenido de los PDF y del catálogo, para detectar cambios."""
    h = hashlib.sha256()
    for ruta in sorted(carpeta.glob("*.pdf")) + sorted(carpeta.glob("catalogo.json")):
        h.update(ruta.name.encode())
        h.update(ruta.read_bytes())
    return h.hexdigest()[:16]


def texto_para_vector(f: Fragmento) -> str:
    # Se antepone la etiqueta para que el vector incluya el contexto
    return f"{f.documento}. {f.apartado}. {f.texto}"


def _normalizar(m: np.ndarray) -> np.ndarray:
    normas = np.linalg.norm(m, axis=-1, keepdims=True)
    return m / np.where(normas == 0, 1, normas)


class Indice:
    def __init__(self, fragmentos: list[Fragmento], vectores: np.ndarray,
                 fichas: dict[str, dict] | None = None):
        self.fragmentos = fragmentos
        self.vectores = _normalizar(np.asarray(vectores, dtype=np.float32))
        self.fichas = fichas or {}  # catálogo: archivo -> ficha del documento
        # Las citas de cualquier documento del corpus se reconocen y verifican
        citas.registrar_siglas({f.etiqueta.split(",")[0] for f in fragmentos}
                               | {x.get("sigla") or "" for x in self.fichas.values()})

    def ficha(self, f: Fragmento) -> dict:
        """Ficha del documento de un fragmento (tipo, ámbito, organismo...)."""
        return catalogo.ficha_de(self.fichas, f.archivo) if f.archivo else {}

    # -- Construcción y persistencia ------------------------------------
    @classmethod
    def construir(cls, carpeta_fuentes: Path, carpeta_indice: Path, cliente) -> "Indice":
        """Carga el índice guardado o lo construye si las fuentes cambiaron."""
        huella = huella_fuentes(carpeta_fuentes)
        meta_ruta = carpeta_indice / "fragmentos.json"
        vec_ruta = carpeta_indice / "vectores.npy"

        previos: dict[str, np.ndarray] = {}  # texto -> vector ya calculado
        if meta_ruta.exists() and vec_ruta.exists():
            meta = json.loads(meta_ruta.read_text(encoding="utf-8"))
            guardados = [Fragmento(**f) for f in meta["fragmentos"]]
            vectores_guardados = np.load(vec_ruta)
            if meta.get("huella") == huella and meta.get("version") == VERSION_INDICE:
                return cls(guardados, vectores_guardados, catalogo.cargar(carpeta_fuentes))
            if len(guardados) == len(vectores_guardados):
                previos = {texto_para_vector(f): v for f, v in zip(guardados, vectores_guardados)}

        frags = cargar_fuentes(carpeta_fuentes)
        if not frags:
            raise FileNotFoundError(f"No hay PDF en {carpeta_fuentes}")
        # Solo se piden a la API los vectores de textos nuevos o modificados:
        # agregar un documento no obliga a recalcular los demás.
        textos = [texto_para_vector(f) for f in frags]
        faltan = list(dict.fromkeys(t for t in textos if t not in previos))
        if faltan:
            nuevos = cliente.embeddings(faltan, "RETRIEVAL_DOCUMENT")
            previos.update({t: np.asarray(v, dtype=np.float32) for t, v in zip(faltan, nuevos)})
        vectores = np.array([previos[t] for t in textos], dtype=np.float32)

        carpeta_indice.mkdir(parents=True, exist_ok=True)
        np.save(vec_ruta, vectores)
        meta_ruta.write_text(json.dumps(
            {"huella": huella, "version": VERSION_INDICE, "fragmentos": [f.a_dict() for f in frags]},
            ensure_ascii=False, indent=1), encoding="utf-8")
        return cls(frags, vectores, catalogo.cargar(carpeta_fuentes))

    # -- Búsqueda ---------------------------------------------------------
    def buscar(self, vector_consulta, k: int = 4, max_por_documento: int | None = None,
               margen: float = 0.08) -> list[Resultado]:
        """Los k fragmentos más similares a la consulta.

        Con max_por_documento, un mismo documento aporta como máximo esa
        cantidad mientras haya fragmentos de otros documentos a menos de
        `margen` de similitud del mejor. Así un código con muchas pautas casi
        iguales (la SPJ) no ocupa todos los puestos cuando otro documento
        trata lo mismo. Si no hay otros documentos cerca, se completa con los
        más similares, sin forzar fragmentos poco pertinentes."""
        q = _normalizar(np.asarray(vector_consulta, dtype=np.float32).reshape(1, -1))
        similitudes = (self.vectores @ q.T).ravel()
        orden = [int(i) for i in np.argsort(-similitudes)]
        if not max_por_documento or not orden:
            elegidos = orden[:k]
        else:
            minimo = similitudes[orden[0]] - margen
            elegidos, por_documento = [], {}
            for i in orden:
                if len(elegidos) == k or similitudes[i] < minimo:
                    break
                f = self.fragmentos[i]
                doc = f.archivo or f.documento
                if por_documento.get(doc, 0) < max_por_documento:
                    elegidos.append(i)
                    por_documento[doc] = por_documento.get(doc, 0) + 1
            # Puestos libres: los más similares que quedaron fuera
            elegidos += [i for i in orden if i not in elegidos][:k - len(elegidos)]
            elegidos.sort(key=lambda i: -similitudes[i])
        return [Resultado(self.fragmentos[i], float(similitudes[i])) for i in elegidos]

    def resumen(self) -> dict[str, int]:
        """Número de fragmentos por documento."""
        conteo: dict[str, int] = {}
        for f in self.fragmentos:
            conteo[f.documento] = conteo.get(f.documento, 0) + 1
        return conteo
