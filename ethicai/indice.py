"""Índice vectorial: almacena los fragmentos y busca los más similares.

La base de conocimiento es pequeña (unos pocos cientos de fragmentos),
así que basta con una matriz de NumPy y similitud de coseno. El índice
se guarda en disco y solo se recalcula si cambian los PDF.
"""

from __future__ import annotations

import hashlib
import json
import logging
import math
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from ethicai import catalogo, citas, config
from ethicai.vectores import partes_para_vector
from ethicai.ingesta import Fragmento, cargar_fuentes

log = logging.getLogger(__name__)

# Textos que se envían a la API por petición al construir el índice. Tras cada
# lote se guarda el avance: si se agota la cuota diaria a mitad de camino (la
# capa gratuita admite unos 1.000 textos al día), lo ya calculado no se pierde.
LOTE_EMBEDDINGS = 50


@dataclass
class Resultado:
    fragmento: Fragmento
    similitud: float
    # El clasificador nombró su apartado ("Guía ADEPA principio 04") porque
    # el mapa del corpus lo da como pertinente para la consulta
    senalado: bool = False


# Sube este número cuando cambie cómo se fragmentan o describen los documentos:
# el índice se rehace, pero reutiliza los vectores de los textos que no cambiaron.
VERSION_INDICE = 8  # 5: documentos con varias partes; 6: modelo local, un vector por trozo; 7: arts. "bis", principios y hallazgos de ADEPA; 8: bloques sin estructura citados por página


def _leer_pendientes(ruta: Path, modelo: str) -> dict[str, np.ndarray]:
    if not ruta.exists():
        return {}
    with np.load(ruta) as datos:  # textos como cadenas: no hace falta pickle
        if str(datos["modelo"]) != modelo:
            return {}
        return {str(t): v for t, v in zip(datos["textos"], datos["vectores"])}


def _guardar_pendientes(ruta: Path, calculados: dict[str, np.ndarray], modelo: str) -> None:
    temporal = ruta.with_name(ruta.stem + "_tmp.npz")
    np.savez(temporal, textos=np.array(list(calculados), dtype=str), modelo=np.array(modelo),
             vectores=np.array(list(calculados.values()), dtype=np.float32))
    temporal.replace(ruta)


# -- Búsqueda por palabras ---------------------------------------------------

_RRF = 60          # constante habitual de la fusión de rangos
_CANDIDATOS = 50   # puestos de cada lista que entran en la fusión
_VACIAS = set("""a al como con de del el en es esta este la las lo los mas o para pero
    por que se sobre su sus un una y puede debe dice the of and to in is for""".split())


def _normalizar_texto(texto: str) -> str:
    sin_tildes = unicodedata.normalize("NFKD", texto.lower()).encode("ascii", "ignore").decode()
    return " ".join(re.findall(r"[a-z0-9]+", sin_tildes))


def _forma_apartado(texto: str) -> str:
    """"Constitución Argentina artículo 14" y la etiqueta "Constitución
    Argentina, art. 14" quedan iguales: "constitucion argentina art 14"."""
    texto = re.sub(r"\b(articulos?|arts?)\b", "art", _normalizar_texto(texto))
    texto = re.sub(r"\b(principio|hallazgo|pauta)s\b", r"\1", texto)
    texto = re.sub(r"\bparrafos?\b", "parr", texto)
    # "art 14 bis" es otro apartado: no debe coincidir con "art 14"
    return re.sub(r"\b(\d+) bis\b", r"\1bis", texto)


_UNIDADES = {"art", "principio", "hallazgo", "pauta", "parr"}


def _expandir_enumeraciones(texto: str) -> str:
    """"ley 25 326 art 5 y art 16" o "guia adepa principio 01 y 02" nombran
    dos apartados: agrega "ley 25 326 art 16" y "guia adepa principio 02",
    con el nombre del documento delante (de una a cinco palabras, una de
    ellas será el nombre exacto)."""
    t = texto.split()
    extra = []
    for i, p in enumerate(t):
        if p not in _UNIDADES or i + 1 >= len(t) or not t[i + 1].isdigit():
            continue
        j = i + 2
        while j < len(t):
            if t[j] in ("y", "e") or t[j] == p:
                j += 1
            elif t[j].isdigit():
                extra += [" ".join(t[i - k:i] + [p, t[j]]) for k in range(1, 6) if i - k >= 0]
                j += 1
            else:
                break
    return " ; ".join([texto, *extra])


def _palabras(texto: str) -> list[str]:
    return [p for p in _normalizar_texto(texto).split() if p not in _VACIAS and len(p) > 1]


class _Palabras:
    """BM25 sobre los fragmentos, y los documentos que nombra una consulta."""

    def __init__(self, textos: list[str], siglas: list[str], etiquetas: list[str] | None = None,
                 k1: float = 1.2, b: float = 0.75):
        self.k1, self.b = k1, b
        docs = [_palabras(t) for t in textos]
        self.largos = np.array([len(d) for d in docs], dtype=np.float32)
        self.media = float(self.largos.mean()) if len(docs) else 1.0
        self.n = len(docs)
        self.apariciones: dict[str, list[tuple[int, int]]] = {}
        for i, d in enumerate(docs):
            for palabra, veces in Counter(d).items():
                self.apariciones.setdefault(palabra, []).append((i, veces))
        # "Ley 25.326" -> "ley 25 326"; las siglas en mayúsculas ("ADEPA" en
        # "Guía ADEPA") también cuentan solas
        self.por_nombre: dict[str, list[int]] = {}
        for i, sigla in enumerate(siglas):
            nombres = {_normalizar_texto(sigla)}
            nombres |= {p.lower() for p in sigla.split() if p.isupper() and len(p) >= 3}
            for nombre in nombres - {""}:
                self.por_nombre.setdefault(nombre, []).append(i)
        # "Constitución Argentina, art. 43 (2)" -> "constitucion argentina art 43"
        self.por_apartado: dict[str, list[int]] = {}
        for i, etiqueta in enumerate(etiquetas or []):
            clave = _forma_apartado(re.sub(r"\s*\(\d+\)$", "", etiqueta))
            if re.search(r"\d", clave):
                self.por_apartado.setdefault(clave, []).append(i)

    def puntuar(self, consulta: str) -> np.ndarray:
        puntos = np.zeros(self.n)
        for palabra in set(_palabras(consulta)):
            lista = self.apariciones.get(palabra)
            if not lista:
                continue
            idf = math.log(1 + (self.n - len(lista) + 0.5) / (len(lista) + 0.5))
            for i, veces in lista:
                norma = self.k1 * (1 - self.b + self.b * self.largos[i] / self.media)
                puntos[i] += idf * veces * (self.k1 + 1) / (veces + norma)
        return puntos

    def grupos_apartados(self, consulta: str) -> list[list[int]]:
        """Fragmentos de cada apartado nombrado en la consulta, por apartado
        ("Ley 25.326, art. 16" tiene dos: "(1)" y "(2)")."""
        texto = f" {_expandir_enumeraciones(_forma_apartado(consulta))} "
        return [filas for clave, filas in self.por_apartado.items() if f" {clave} " in texto]

    def apartados(self, consulta: str) -> list[int]:
        return sorted({i for filas in self.grupos_apartados(consulta) for i in filas})

    def nombrados(self, consulta: str) -> list[int]:
        texto = f" {_normalizar_texto(consulta)} "
        return sorted({i for nombre, filas in self.por_nombre.items()
                       if f" {nombre} " in texto for i in filas})


def huella_fuentes(carpeta: Path) -> str:
    """Hash del contenido de los PDF y del catálogo, para detectar cambios.

    Los PDF se ordenan por nombre como texto, que distingue mayúsculas igual
    en todos los sistemas. Ordenar las rutas no servía: Windows ignora las
    mayúsculas y Linux no ("Ley-..." y "LGPD-..." quedaban al revés), así que
    en Streamlit Cloud la huella nunca coincidía con la guardada y cada
    arranque releía todos los PDF y recalculaba vectores.
    """
    h = hashlib.sha256()
    pdfs = sorted(carpeta.glob("*.pdf"), key=lambda r: r.name)
    for ruta in pdfs + sorted(carpeta.glob("catalogo.json")):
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
                 fichas: dict[str, dict] | None = None, trozos: list[int] | None = None):
        self.fragmentos = fragmentos
        self.vectores = _normalizar(np.asarray(vectores, dtype=np.float32))
        # Fila de `vectores` -> fragmento: con el modelo local cada fragmento
        # tiene un vector por trozo (trozos[i] filas); con Gemini, uno solo
        self.fila = np.repeat(np.arange(len(fragmentos)), trozos or [1] * len(fragmentos))
        if len(self.fila) != len(self.vectores):
            raise ValueError("el número de vectores no coincide con los trozos de los fragmentos")
        self._palabras: _Palabras | None = None
        self.fichas = fichas or {}  # catálogo: archivo -> ficha del documento
        self.pendientes = 0  # vectores que faltaron (índice anterior en uso)
        self.registrar_siglas()

    def registrar_siglas(self) -> None:
        """Las citas de cualquier documento del corpus se reconocen y verifican.

        La app lo repite en cada ejecución: si recarga el módulo de citas
        (cambio de código) y el índice viene de la caché, el módulo nuevo
        no conocería las siglas y ninguna cita se vería como insignia."""
        citas.registrar_siglas({f.etiqueta.split(",")[0] for f in self.fragmentos}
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
        pendientes_ruta = carpeta_indice / "vectores_pendientes.npz"

        # Los vectores de modelos distintos no se pueden comparar: si cambia el
        # modelo de embeddings, no se reutiliza nada de lo guardado
        modelo = config.MODELO_EMBEDDINGS
        previos: dict[str, np.ndarray] = {}  # texto -> vector ya calculado
        anterior = None  # índice guardado, aunque esté desactualizado
        if meta_ruta.exists() and vec_ruta.exists():
            meta = json.loads(meta_ruta.read_text(encoding="utf-8"))
            mismo_modelo = meta.get("modelo", "gemini-embedding-001") == modelo
            guardados = [Fragmento(**f) for f in meta["fragmentos"]]
            vectores_guardados = np.load(vec_ruta)
            trozos_guardados = meta.get("trozos") or [1] * len(guardados)
            if mismo_modelo and meta.get("huella") == huella and meta.get("version") == VERSION_INDICE:
                return cls(guardados, vectores_guardados, catalogo.cargar(carpeta_fuentes), trozos_guardados)
            if mismo_modelo and sum(trozos_guardados) == len(vectores_guardados):
                anterior = (guardados, vectores_guardados)
                fila = 0
                for f, n in zip(guardados, trozos_guardados):
                    partes = partes_para_vector(texto_para_vector(f), modelo)
                    if len(partes) == n:  # si cambió cómo se trocea, no se reutiliza
                        previos.update(zip(partes, vectores_guardados[fila:fila + n]))
                    fila += n
        calculados = _leer_pendientes(pendientes_ruta, modelo)  # de una construcción interrumpida
        previos.update(calculados)

        frags = cargar_fuentes(carpeta_fuentes)
        if not frags:
            raise FileNotFoundError(f"No hay PDF en {carpeta_fuentes}")
        # Solo se piden a la API los vectores de textos nuevos o modificados:
        # agregar un documento no obliga a recalcular los demás.
        partes = [partes_para_vector(texto_para_vector(f), modelo) for f in frags]
        textos = [t for ps in partes for t in ps]
        faltan = list(dict.fromkeys(t for t in textos if t not in previos))
        carpeta_indice.mkdir(parents=True, exist_ok=True)
        for i in range(0, len(faltan), LOTE_EMBEDDINGS):
            lote = faltan[i:i + LOTE_EMBEDDINGS]
            try:
                nuevos = cliente.embeddings(lote, "RETRIEVAL_DOCUMENT")
            except Exception:
                if not anterior:
                    raise
                # Sin cuota: se sigue con el índice anterior (sin los documentos
                # nuevos) y la próxima vez se continúa desde aquí
                log.exception("índice incompleto: faltan %d de %d vectores; se usa el índice anterior",
                              len(faltan) - i, len(faltan))
                indice = cls(*anterior, catalogo.cargar(carpeta_fuentes), trozos_guardados)
                indice.pendientes = len(faltan) - i
                return indice
            lote_vectores = {t: np.asarray(v, dtype=np.float32) for t, v in zip(lote, nuevos)}
            previos.update(lote_vectores)
            calculados.update(lote_vectores)
            if i + LOTE_EMBEDDINGS < len(faltan):
                _guardar_pendientes(pendientes_ruta, calculados, modelo)
        vectores = np.array([previos[t] for t in textos], dtype=np.float32)

        np.save(vec_ruta, vectores)
        meta_ruta.write_text(json.dumps(
            {"huella": huella, "version": VERSION_INDICE, "modelo": modelo,
             "trozos": [len(ps) for ps in partes], "fragmentos": [f.a_dict() for f in frags]},
            ensure_ascii=False, indent=1), encoding="utf-8")
        pendientes_ruta.unlink(missing_ok=True)
        return cls(frags, vectores, catalogo.cargar(carpeta_fuentes), [len(ps) for ps in partes])

    # -- Búsqueda ---------------------------------------------------------
    def similitudes(self, vector_consulta) -> np.ndarray:
        """Similitud de coseno de cada fragmento con la consulta: la de su
        trozo más parecido."""
        q = _normalizar(np.asarray(vector_consulta, dtype=np.float32).reshape(1, -1))
        por_fila = (self.vectores @ q.T).ravel()
        similitudes = np.full(len(self.fragmentos), -1.0, dtype=np.float32)
        np.maximum.at(similitudes, self.fila, por_fila)
        return similitudes

    def buscar(self, vector_consulta, k: int = 4, max_por_documento: int | None = None,
               margen: float = 0.08, consulta: str = "") -> list[Resultado]:
        """Los k fragmentos más pertinentes para la consulta.

        Con el texto de la `consulta`, la búsqueda es híbrida (ver _hibrida):
        combina el parecido de significado con las palabras que coinciden.

        Con max_por_documento, un mismo documento aporta como máximo esa
        cantidad mientras haya fragmentos de otros documentos a menos de
        `margen` de similitud del mejor. Así un código con muchas pautas casi
        iguales (la SPJ) no ocupa todos los puestos cuando otro documento
        trata lo mismo. Si no hay otros documentos cerca, se completa con los
        más similares, sin forzar fragmentos poco pertinentes."""
        similitudes = self.similitudes(vector_consulta)
        if consulta.strip():
            return self._hibrida(similitudes, consulta, k, max_por_documento)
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

    def _hibrida(self, similitudes: np.ndarray, consulta: str, k: int,
                 max_por_documento: int | None) -> list[Resultado]:
        """Fusión de rangos (RRF) entre la búsqueda por significado y la de
        palabras (BM25), más un empujón a los documentos que la consulta nombra
        ("¿Qué dice Chequeado...?", "la Ley 25.326"). Con el modelo local, que
        es pequeño, las palabras rescatan nombres propios, siglas y números de
        ley que el vector capta mal; el vector encuentra lo que se dice con
        otras palabras o en otro idioma."""
        if self._palabras is None:
            self._palabras = _Palabras([texto_para_vector(f) for f in self.fragmentos],
                                       [f.etiqueta.split(",")[0] for f in self.fragmentos],
                                       [f.etiqueta for f in self.fragmentos])
        puntos = np.zeros(len(self.fragmentos))
        for rango, i in enumerate(np.argsort(-similitudes)[:_CANDIDATOS]):
            puntos[i] += 1 / (_RRF + rango)
        bm25 = self._palabras.puntuar(consulta)
        for rango, i in enumerate(np.argsort(-bm25)[:_CANDIDATOS]):
            if bm25[i] > 0:
                puntos[i] += 1 / (_RRF + rango)
        puntos[self._palabras.nombrados(consulta)] += 1 / _RRF
        # Un apartado nombrado con su número ("Constitución Argentina artículo
        # 14", "Guía ADEPA principio 04"; el clasificador los agrega a la
        # consulta) pasa delante: es el texto exacto de la norma que se busca
        puntos[self._palabras.apartados(consulta)] += 2 / _RRF
        orden = [int(i) for i in np.argsort(-puntos)]
        # Cada apartado nombrado entra con su mejor fragmento antes de que
        # otro ocupe un segundo puesto (ADEPA 2026 hallazgo 01 tiene dos
        # trozos y dejaba fuera el art. 14 bis); con más apartados que
        # puestos, entra primero el de más puntos de cada documento: al
        # comparar tres países, ninguno se queda sin su ley
        grupos = self._palabras.grupos_apartados(consulta)
        primeros = sorted({max(g, key=lambda i: puntos[i]) for g in grupos},
                          key=lambda i: -puntos[i])
        if len(primeros) > k:
            vistos, vuelta = {}, {}
            for i in primeros:
                doc = self.fragmentos[i].archivo or self.fragmentos[i].documento
                vuelta[i] = vistos[doc] = vistos.get(doc, 0) + 1
            primeros = sorted(primeros, key=lambda i: vuelta[i])[:k]  # orden estable
        elegidos, por_documento = [int(i) for i in primeros], {}
        # El otro trozo de un apartado que ya entró (hallazgo 04 (1) y (2)) no
        # ocupa un puesto libre mientras haya fragmentos de otros apartados
        hermanos = {int(i) for g in grupos if set(map(int, g)) & set(elegidos)
                    for i in g} - set(elegidos)
        for i in elegidos:
            doc = self.fragmentos[i].archivo or self.fragmentos[i].documento
            por_documento[doc] = por_documento.get(doc, 0) + 1
        for i in orden[:_CANDIDATOS]:
            if len(elegidos) == k:
                break
            if i in elegidos or i in hermanos:
                continue
            doc = self.fragmentos[i].archivo or self.fragmentos[i].documento
            if not max_por_documento or por_documento.get(doc, 0) < max_por_documento:
                elegidos.append(i)
                por_documento[doc] = por_documento.get(doc, 0) + 1
        elegidos += [i for i in orden if i not in elegidos][:k - len(elegidos)]
        senalados = set(self._palabras.apartados(consulta))
        return [Resultado(self.fragmentos[i], float(similitudes[i]), i in senalados)
                for i in elegidos]

    def por_ambito(self) -> dict[str, list[str]]:
        """{país o ámbito de la ficha: sus documentos}; "" si no tienen ficha."""
        grupos: dict[str, list[str]] = {}
        for documento, f in {f.documento: f for f in self.fragmentos}.items():
            grupos.setdefault(self.ficha(f).get("ambito") or "", []).append(documento)
        return grupos

    def resumen(self) -> dict[str, int]:
        """Número de fragmentos por documento."""
        conteo: dict[str, int] = {}
        for f in self.fragmentos:
            conteo[f.documento] = conteo.get(f.documento, 0) + 1
        return conteo
