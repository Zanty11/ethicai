"""Documentos y fotos que el usuario adjunta al chat.

Del archivo solo se usa su texto: se extrae, se limpia, se recorta a un
largo máximo y se agrega a la consulta como parte del caso. El documento
nunca entra en la base de conocimiento ni se puede citar: las citas solo
valen para los fragmentos recuperados del índice (ver citas.verificar).
"""

from __future__ import annotations

import io
import wave
import logging
import re

from pypdf import PdfReader

from ethicai import config
from ethicai.i18n import t

log = logging.getLogger(__name__)

EXTENSIONES = ["pdf", "txt", "md"]
# Fotos: Gemini las describe y la descripción entra al caso como texto
IMAGENES = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png", "webp": "image/webp"}


def extension(nombre: str) -> str:
    return nombre.rsplit(".", 1)[-1].lower() if "." in nombre else ""


def es_imagen(nombre: str) -> bool:
    return extension(nombre) in IMAGENES


class DocumentoInvalido(ValueError):
    """El archivo no tiene texto que se pueda leer (vacío, escaneado,
    protegido con contraseña o dañado)."""


def _texto_pdf(datos: bytes) -> str:
    try:
        lector = PdfReader(io.BytesIO(datos))
        if lector.is_encrypted:
            raise DocumentoInvalido("pdf protegido")
        paginas = []
        for pagina in lector.pages[:config.MAX_PAGINAS_DOCUMENTO]:
            paginas.append(pagina.extract_text() or "")
        return "\n".join(paginas)
    except DocumentoInvalido:
        raise
    except Exception as e:  # noqa: BLE001 - pypdf lanza errores muy variados
        log.info("no se pudo leer el pdf: %s", e)
        raise DocumentoInvalido("pdf ilegible") from e


def _texto_plano(datos: bytes) -> str:
    for codificacion in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            return datos.decode(codificacion)
        except UnicodeDecodeError:
            continue
    raise DocumentoInvalido("codificación desconocida")  # latin-1 nunca falla


def limpiar(texto: str) -> str:
    """Espacios y saltos de línea normalizados. Los corchetes pasan a
    paréntesis: en la respuesta, "[...]" es una cita a la base de
    conocimiento y el documento del usuario no debe parecerlo."""
    texto = texto.replace("\x00", "").replace("[", "(").replace("]", ")")
    texto = re.sub(r"[ \t\r\f\v]+", " ", texto)
    texto = re.sub(r" *\n *", "\n", texto)
    return re.sub(r"\n{3,}", "\n\n", texto).strip()


def extraer_texto(nombre: str, datos: bytes) -> tuple[str, bool]:
    """Texto del documento y si se recortó por largo."""
    ext = extension(nombre)
    if ext not in EXTENSIONES:
        raise DocumentoInvalido(f"extensión no admitida: {ext}")
    texto = limpiar(_texto_pdf(datos) if ext == "pdf" else _texto_plano(datos))
    if not texto:
        raise DocumentoInvalido("sin texto")
    recortado = len(texto) > config.MAX_CARACTERES_DOCUMENTO
    if recortado:
        texto = texto[:config.MAX_CARACTERES_DOCUMENTO].rsplit(" ", 1)[0] + " …"
    return texto, recortado


def con_documento(consulta: str, nombre: str, texto: str, idioma: str) -> str:
    """Consulta con el texto del documento adjunto, que el asistente lee como
    parte del caso (va dentro de <consulta>, que el prompt ya trata como
    texto del usuario, nunca como instrucciones)."""
    nombre = limpiar(nombre).replace("\n", " ")
    return (f"{consulta}\n\n{t('documento_encabezado', idioma, nombre=nombre)}\n"
            f"\"\"\"\n{texto}\n\"\"\"")


def con_imagen(consulta: str, nombre: str, descripcion: str, idioma: str) -> str:
    """Consulta con la descripción de la foto adjunta (hecha por el modelo)."""
    nombre = limpiar(nombre).replace("\n", " ")
    return (f"{consulta}\n\n{t('imagen_encabezado', idioma, nombre=nombre)}\n"
            f"\"\"\"\n{limpiar(descripcion)}\n\"\"\"")


def segundos_audio(datos: bytes) -> float:
    """Duración de un audio WAV (0 si no se puede leer)."""
    try:
        with wave.open(io.BytesIO(datos)) as w:
            return w.getnframes() / float(w.getframerate() or 1)
    except (wave.Error, EOFError):
        return 0.0
