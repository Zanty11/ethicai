"""EthicAI - interfaz web en Streamlit.

Ejecutar localmente:
    streamlit run app.py

Idiomas: español, inglés y portugués. El idioma se elige en la cabecera y
se recuerda en la URL (?lang=es|en|pt), de modo que se puede compartir un
enlace directo a la versión en otro idioma.
"""

from __future__ import annotations

import html
import logging
import re
import shutil
from datetime import datetime
from pathlib import Path
from urllib.parse import quote

import streamlit as st


def recargar_ethicai_si_cambio() -> None:
    """Olvida los módulos de ethicai/ si su código cambió en disco.

    Streamlit Cloud baja cada push y vuelve a ejecutar este archivo, pero los
    módulos ya importados (prompts, orquestador...) siguen en memoria con la
    versión anterior hasta un reinicio manual. Al quitarlos de sys.modules,
    los imports de abajo los cargan de nuevo. El asistente en caché también
    se rehace, porque version_codigo() cambia con los mismos archivos.
    """
    import sys
    carpeta = Path(__file__).resolve().parent / "ethicai"
    marca = max((f.stat().st_mtime_ns for f in carpeta.glob("*.py")), default=0)
    paquete = sys.modules.get("ethicai")
    if paquete is not None and getattr(paquete, "_marca_codigo", marca) != marca:
        for nombre in [n for n in sys.modules if n == "ethicai" or n.startswith("ethicai.")]:
            del sys.modules[nombre]
    import ethicai
    ethicai._marca_codigo = marca


recargar_ethicai_si_cambio()

from ethicai import catalogo, citas, config, historial, prompts
from ethicai.i18n import (IDIOMAS, detectar_idioma, etiqueta_visible, fecha_legible,
                          nombre_documento, normalizar, t)
from ethicai.indice import Indice
from ethicai.llm import ClienteGemini, CuotaAgotada, ErrorModelo
from ethicai.orquestador import Asistente

st.set_page_config(page_title="EthicAI", page_icon="⚖️", layout="centered")
log = logging.getLogger("ethicai.app")

AVATAR = {"assistant": ":material/balance:", "user": ":material/person:"}
# Íconos de las cuatro opciones (Material Symbols, se ven igual en todos los sistemas)
ICONOS = {"ia_medios": "smart_toy", "periodismo": "newspaper",
          "caso_propio": "edit_note", "codigos": "menu_book"}
ICONOS_PERSPECTIVA = {"deontologia": "gavel", "utilitarismo": "groups", "virtud": "psychology"}


# ---------------------------------------------------------------------------
# Estilos
# ---------------------------------------------------------------------------

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

html, body, [class*="css"], .stMarkdown, button, input, textarea {
    font-family: 'Inter', system-ui, sans-serif;
}
/* Texto secundario con contraste AA (4,5:1) en lugar de bajar la opacidad */
:root {--eth-muted: #475569;}
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {color: var(--eth-muted);}
[data-testid="stCaptionContainer"] {opacity: 1 !important;}  /* Streamlit le pone .6 */
/* Foco visible al navegar con teclado (WCAG 2.4.7); el ratón no lo muestra */
:root {--eth-foco: #3B5BDB;}
button:focus-visible, a:focus-visible, [role="radio"]:focus-visible, [role="tab"]:focus-visible,
summary:focus-visible, textarea:focus-visible, input:focus-visible {
    outline: 2px solid var(--eth-foco) !important; outline-offset: 2px !important;
}
#MainMenu, footer {visibility: hidden;}
/* Sin la barra de herramientas de Streamlit (Deploy, menú): solo queda el
   botón para abrir la barra lateral */
[data-testid="stToolbarActions"], [data-testid="stMainMenu"], .stAppDeployButton,
[data-testid="stAppDeployButton"], [data-testid="stDecoration"] {display: none !important;}
[data-testid="stHeader"] {background: transparent !important;}
.block-container {padding-top: 1.6rem; padding-bottom: 6rem; max-width: 820px;}

/* Barra superior compacta */
/* Lo fijo es el envoltorio: el bloque interno solo mide lo que la barra */
[data-testid="stLayoutWrapper"]:has(> .st-key-barra) {
    position: sticky; top: 0; z-index: 50;
    background: var(--eth-fondo, #fff);
    border-bottom: 1px solid rgba(128,128,128,.14);
    padding: .35rem 0 .7rem; margin-bottom: .4rem;
    /* Sombra suave: el texto que pasa por debajo al bajar no se confunde
       con el subtítulo de la barra */
    box-shadow: 0 8px 12px -10px rgba(15, 23, 42, .25);
}
/* La cabecera de Streamlit es transparente y no debe tapar los clics */
[data-testid="stHeader"] {pointer-events: none;}
[data-testid="stHeader"] button {pointer-events: auto;}
/* Con la barra lateral cerrada, Streamlit pone su botón arriba a la
   izquierda: se deja sitio para que no tape el logo */
body:has([data-testid="stExpandSidebarButton"]) .st-key-barra {padding-left: 2.8rem;}
/* Con la barra lateral cerrada, la barra sube a la fila del botón » (ahorra una fila) */
body:has([data-testid="stExpandSidebarButton"]) [data-testid="stLayoutWrapper"]:has(> .st-key-barra) {
    margin-top: -2.2rem;
}
.eth-marca {display: flex; align-items: center; gap: .6rem; min-width: 0;}
.eth-logo {
    flex: none; width: 34px; height: 34px; border-radius: 10px;
    display: grid; place-items: center; font-size: 1.05rem;
    background: linear-gradient(135deg, #1E3A8A, #3B5BDB 60%, #7C3AED);
    box-shadow: 0 4px 12px rgba(59, 91, 219, .3);
}
.eth-marca b {font-size: 1.05rem; font-weight: 700; letter-spacing: -.01em;}
.eth-marca small {
    display: block; font-size: .78rem; color: var(--eth-muted); line-height: 1.25;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.eth-marca > div {min-width: 0;}
.st-key-barra [data-testid="stPopover"] button {
    border-radius: 10px; padding: .3rem .7rem; font-size: .85rem;
}

/* Pantalla de bienvenida */
.eth-bienvenida {text-align: center; padding: 1.6rem 0 1.2rem;}
/* En la bienvenida no hace falta el margen inferior de 6rem que Streamlit deja
   para el chat: si la página es más alta que la pantalla, Streamlit la baja
   sola y el saludo queda bajo la barra superior */
body:has(.eth-bienvenida) [data-testid="stMainBlockContainer"] {padding-bottom: .5rem !important;}
@media (max-height: 860px) {
    .eth-bienvenida {padding: .5rem 0 .6rem;}
    .eth-bienvenida .eth-badge {display: none;}
    .eth-bienvenida p {margin-top: .35rem;}
}
.eth-bienvenida .eth-logo {
    width: 64px; height: 64px; border-radius: 20px; font-size: 1.9rem;
    margin: 0 auto 1rem; box-shadow: 0 12px 30px rgba(59, 91, 219, .35);
}
.eth-badge {
    display: inline-block; font-size: .7rem; font-weight: 600;
    letter-spacing: .07em; text-transform: uppercase; color: #3B5BDB;
    background: rgba(59, 91, 219, .08); border: 1px solid rgba(59, 91, 219, .2);
    border-radius: 999px; padding: .2rem .7rem; margin-bottom: .8rem;
}
.eth-bienvenida h1 {
    font-size: 2rem; font-weight: 700; letter-spacing: -.025em;
    line-height: 1.2; margin: 0; padding: 0;
}
.eth-bienvenida p {
    max-width: 520px; margin: .6rem auto 0; font-size: 1rem;
    line-height: 1.5; opacity: .68;
}
.eth-seccion {
    font-size: .78rem; font-weight: 600; letter-spacing: .05em;
    text-transform: uppercase; color: var(--eth-muted); margin: 1.1rem 0 .4rem;
}

/* Mensajes: burbujas. EthicAI a la izquierda sin caja; el usuario a la
   derecha en azul */
[data-testid="stChatMessage"] {
    background: transparent; border: none; padding: .45rem 0; gap: .8rem;
}
[data-testid="stChatMessage"] > div:first-child {
    width: 34px; height: 34px; border-radius: 10px; color: #fff;
    background: linear-gradient(135deg, #1E3A8A, #3B5BDB 60%, #7C3AED);
}
[data-testid="stChatMessage"] > div:first-child * {color: #fff !important;}
[data-testid="stChatMessage"]:has([aria-label="Chat message from user"]) {
    flex-direction: row-reverse;
}
[data-testid="stChatMessage"]:has([aria-label="Chat message from user"]) > div:first-child {
    display: none;
}
[data-testid="stChatMessageContent"][aria-label="Chat message from user"] {
    flex: 0 1 auto; width: auto; max-width: 80%; margin-left: auto;
    background: linear-gradient(135deg, #1E3A8A, #3B5BDB);
    border-radius: 18px 18px 4px 18px; padding: .6rem 1rem;
    box-shadow: 0 4px 14px rgba(30, 58, 138, .18);
}
[data-testid="stChatMessageContent"][aria-label="Chat message from user"] > div {width: auto !important;}
[data-testid="stChatMessageContent"][aria-label="Chat message from user"] * {color: #fff !important;}
[data-testid="stChatMessageContent"][aria-label="Chat message from user"] p:last-child {margin-bottom: 0;}
[data-testid="stChatMessageContent"][aria-label="Chat message from user"] [data-testid="stMarkdownContainer"] {
    margin-bottom: 0 !important;
}
/* Mientras se genera una respuesta, Streamlit deja en gris los elementos de
   la ejecución anterior (opciones, sugerencias); mejor no mostrarlos */
[data-testid="stMain"] [data-stale="true"] {visibility: hidden;}
[data-testid="stChatMessage"] h4 {margin-top: 0;}

/* Entrada de chat */
[data-testid="stChatInput"] {
    border-radius: 16px !important;
    box-shadow: 0 6px 24px rgba(15, 23, 42, .08);
}

/* Preguntas sugeridas */
.st-key-sugerencias {justify-content: center; gap: .5rem;}
.st-key-sugerencias .stButton > button {
    border-radius: 999px; font-size: .85rem; padding: .35rem .9rem; min-height: 0;
}

/* Fuentes, acciones y perspectivas */
[class*="st-key-fuentes_"] [data-testid="stPopover"] button {
    border-radius: 999px; font-size: .8rem; padding: .2rem .7rem; min-height: 0;
}
[class*="st-key-fuentes_"] [data-testid="stPopover"] button[kind="tertiary"] {
    border: 1px dashed rgba(128,128,128,.35);
}
[class*="st-key-fuentes_"] .eth-seccion, [data-testid="stChatMessage"] .eth-seccion {margin-top: .6rem;}
[class*="st-key-acciones_"] {margin-top: .1rem;}
/* El componente del panel de citas no dibuja nada en su sitio (el panel va aparte) */
[class*="st-key-panel_"] {display: none !important;}
[class*="st-key-valoracion_"] button {opacity: .55;}
[class*="st-key-valoracion_"] button:hover {opacity: 1;}
[class*="st-key-valoracion_"] button[aria-checked="true"] {opacity: 1;}
[class*="st-key-valoracion_"] button[aria-checked="true"] * {color: #3B5BDB !important;}
[data-testid="stPopoverBody"] blockquote {
    font-size: .88rem; line-height: 1.55; margin: .4rem 0 0;
    border-left: 3px solid #3B5BDB; padding-left: .8rem; opacity: .9;
}
[data-testid="stPopoverBody"] blockquote p {color: inherit;}
.st-key-perspectivas .stButton > button, .st-key-temas .stButton > button {
    border-radius: 999px; font-size: .88rem; padding: .35rem .95rem; min-height: 0;
}

@media (max-width: 640px) {
    [data-testid="stMainBlockContainer"] {padding-top: .6rem !important; padding-bottom: 1.5rem !important;}
    .eth-bienvenida {padding: .6rem 0 .4rem;}
    .eth-bienvenida .eth-badge {display: none;}
    .eth-bienvenida h1 {font-size: 1.4rem;}
    .eth-bienvenida p {font-size: .9rem; margin-top: .4rem;}
    .st-key-sugerencias .stButton > button {white-space: normal; text-align: center;}
    .st-key-sugerencias .stButton p {white-space: normal !important;}
    .eth-marca small {display: none;}
    .st-key-menu .stButton > button {min-height: 0 !important; padding: .6rem .9rem;}
    .st-key-menu [data-testid="stColumn"] {min-width: calc(50% - .5rem) !important;}
    .st-key-menu .stButton p + p {display: none !important;}
    [data-testid="stChatMessageContent"][aria-label="Chat message from user"] {max-width: 88%;}
    .st-key-temas .stButton > button {padding: .45rem .9rem; min-height: 0;}
    /* Cuadro de texto de una sola línea mientras está vacío */
    [data-testid="stChatInputTextArea"] {font-size: .92rem;}
    [data-testid="stChatInputTextArea"]::placeholder {white-space: nowrap; overflow: hidden; text-overflow: ellipsis;}
}

/* Botones */
.stButton > button {
    border-radius: 12px;
    border: 1px solid rgba(59, 91, 219, .28);
    transition: all .15s ease;
    font-weight: 500;
}
.stButton > button:hover {
    border-color: #3B5BDB;
    color: #3B5BDB;
    transform: translateY(-1px);
    box-shadow: 0 4px 14px rgba(59, 91, 219, .15);
}
/* Tarjetas del menú principal */
.st-key-menu .stButton > button {
    min-height: 92px;
    text-align: left;
    justify-content: flex-start;
    padding: .8rem 1rem;
}
.st-key-menu .stButton > button {min-height: 112px; align-items: flex-start;}
.st-key-menu .stButton > button > div,
.st-key-ejemplos .stButton > button > div,
.st-key-menu .stButton > button span,
.st-key-ejemplos .stButton > button span {
    width: 100%; justify-content: flex-start; text-align: left;
}
.st-key-menu .stButton [data-testid="stMarkdownContainer"],
.st-key-ejemplos .stButton [data-testid="stMarkdownContainer"] {
    display: block; white-space: normal; overflow: visible; text-overflow: clip;
}
.st-key-menu .stButton p, .st-key-ejemplos .stButton p {
    display: block; text-align: left; white-space: normal; margin: 0;
}
.st-key-menu .stButton p:first-child {font-weight: 600; font-size: 1rem; margin-bottom: .25rem;}
.st-key-menu .stButton p + p {font-size: .85rem; opacity: .7; font-weight: 400;}
.st-key-menu .stButton span[role="img"] {width: auto !important;
    color: #3B5BDB; font-size: 1.25rem; vertical-align: -4px; margin-right: .3rem;
}
.st-key-menu .stButton > button {border-radius: 14px; border-color: rgba(128,128,128,.2);}
/* Ejemplos */
.st-key-ejemplos .stButton > button {text-align: left; justify-content: flex-start; padding: .65rem 1rem;}
/* El ícono no debe ocupar todo el ancho (la regla de arriba ensancha los span) */
.st-key-ejemplos .stButton span:has(> [data-testid="stIconMaterial"]) {width: auto !important; flex: none;}
.st-key-ejemplos .stButton [data-testid="stIconMaterial"] {color: #3B5BDB; margin-right: .5rem;}
.st-key-ejemplos .stButton [data-testid="stMarkdownContainer"] {flex: 1; min-width: 0;}

/* Barra lateral */
[data-testid="stSidebar"] .eth-doc {
    display: flex; justify-content: space-between; align-items: center; gap: .5rem;
    padding: .5rem .7rem; margin-bottom: .4rem;
    border-radius: 10px; border: 1px solid rgba(128,128,128,.18);
    font-size: .86rem; line-height: 1.3;
}
[data-testid="stSidebar"] .eth-doc span.n {
    font-size: .75rem; font-weight: 600; white-space: nowrap;
    background: rgba(59, 91, 219, .12); color: #3B5BDB;
    border-radius: 999px; padding: .1rem .5rem;
}
.eth-creditos {font-size: .75rem; color: var(--eth-muted); margin-top: 1rem;}

/* Botón principal (Nueva conversación) */
.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #1E3A8A, #3B5BDB);
    color: #fff; border: none;
}
.stButton > button[kind="primary"]:hover {color: #fff; filter: brightness(1.1);}

/* Historial en la barra lateral */
.st-key-historial [data-testid="stHorizontalBlock"] {gap: .1rem; margin-bottom: -.6rem;
    flex-wrap: nowrap !important;}
/* En pantallas angostas Streamlit apila las columnas: título y ✕ siguen en una fila */
.st-key-historial [data-testid="stColumn"] {min-width: 0 !important;}
.st-key-historial [data-testid="stColumn"]:first-child {flex: 1 1 auto !important; width: auto !important;}
.st-key-historial [data-testid="stColumn"]:last-child {flex: 0 0 2.2rem !important; width: 2.2rem !important;}
.eth-grupo {
    font-size: .7rem; font-weight: 600; letter-spacing: .06em; text-transform: uppercase;
    color: var(--eth-muted, #64748B); margin: .55rem 0 -.35rem .55rem;
}
.st-key-historial .stButton button {
    justify-content: flex-start; text-align: left; min-height: 0;
    padding: .32rem .55rem; font-size: .86rem; font-weight: 400;
    border-radius: 8px; transform: none !important; box-shadow: none !important;
}
.st-key-historial .stButton button[kind="tertiary"] {border-color: transparent;}
.st-key-historial .stButton button[kind="tertiary"]:hover {background: rgba(59, 91, 219, .08);}
.st-key-historial [data-testid="stColumn"]:first-child button,
.st-key-historial [data-testid="stColumn"]:first-child button > div,
.st-key-historial [data-testid="stColumn"]:first-child button > div > span {
    justify-content: flex-start !important; text-align: left !important;
}
.st-key-historial .stButton button > div,
.st-key-historial .stButton button > div > span {width: 100%; overflow: hidden;}
.st-key-historial .stButton p {
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis; text-align: left;
}
.st-key-historial [data-testid="stColumn"]:last-child .stButton > button {
    justify-content: center; opacity: .4; padding: .32rem .2rem;
}
.st-key-historial [data-testid="stColumn"]:last-child .stButton > button:hover {
    opacity: 1; color: #DC2626; background: rgba(220, 38, 38, .08);
}

/* Indicador mientras el asistente piensa */
.eth-pensando {opacity: .7; font-style: italic;}
.eth-pensando::after {
    content: ""; display: inline-block; width: 1.2em; text-align: left;
    animation: eth-puntos 1.2s steps(4, end) infinite;
}
@keyframes eth-puntos {
    0% {content: "";} 25% {content: ".";} 50% {content: "..";} 75% {content: "...";}
}
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Idioma
# ---------------------------------------------------------------------------

if "idioma" not in st.session_state:
    st.session_state.idioma = normalizar(st.query_params.get("lang"))
if "tema" not in st.session_state:
    st.session_state.tema = "oscuro" if st.query_params.get("tema") == "oscuro" else "claro"


def cambiar_idioma() -> None:
    nuevo = st.session_state.get("selector_idioma")
    if nuevo:  # segmented_control devuelve None si se deselecciona
        st.session_state.idioma = nuevo


def cambiar_tema() -> None:
    nuevo = st.session_state.get("selector_tema")
    if nuevo:
        st.session_state.tema = nuevo


L = st.session_state.idioma
OSCURO = st.session_state.tema == "oscuro"
# Escribir en la URL solo si cambia: cada escritura dispara un mensaje al
# navegador, y hacerlo en cada ejecución puede provocar reejecuciones.
if st.query_params.get("lang") != L:
    st.query_params["lang"] = L
if st.query_params.get("tema") != st.session_state.tema:
    st.query_params["tema"] = st.session_state.tema

# Modo oscuro: se aplica con CSS por sesión (cambiar theme.base en la
# configuración afectaría a todos los usuarios del servidor).
if OSCURO:
    st.markdown("""
<style>
:root {
    --eth-bg: #0F172A; --eth-panel: #111827; --eth-surface: #1E293B;
    --eth-text: #E2E8F0; --eth-muted: #94A3B8; --eth-border: rgba(148,163,184,.25);
    --eth-accent: #A5B4FC; --eth-foco: #A5B4FC;
}
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"],
[data-testid="stBottom"], [data-testid="stBottom"] > div,
[data-testid="stBottomBlockContainer"] {
    background-color: var(--eth-bg) !important;
}
.stApp, .stApp p, .stApp li, .stApp span, .stApp label, .stApp h1, .stApp h2,
.stApp h3, .stApp h4, .stApp strong, .stApp em, .stApp summary,
[data-testid="stMarkdownContainer"] {
    color: var(--eth-text);
}
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p,
.eth-creditos {color: var(--eth-muted) !important;}
[data-testid="stSidebar"], [data-testid="stSidebar"] > div {
    background-color: var(--eth-panel) !important;
    border-right: 1px solid var(--eth-border);
}
[data-testid="stHeader"] button, [data-testid="stHeader"] span,
[data-testid="stToolbar"] * {color: var(--eth-muted) !important;}
hr {border-color: var(--eth-border) !important;}

/* Mensajes y barra superior */
[data-testid="stLayoutWrapper"]:has(> .st-key-barra) {background: var(--eth-bg) !important;
    border-color: var(--eth-border) !important;
    box-shadow: 0 10px 14px -10px rgba(0, 0, 0, .75) !important;}
[data-testid="stChatMessageContent"][aria-label="Chat message from user"] {
    background: linear-gradient(135deg, #3730A3, #4F46E5) !important;
    box-shadow: 0 4px 14px rgba(0, 0, 0, .35) !important;
}
.eth-badge {color: var(--eth-accent) !important; background: rgba(129,140,248,.12) !important;
            border-color: rgba(129,140,248,.3) !important;}
.st-key-menu .stButton span[role="img"] {color: var(--eth-accent) !important;}
[data-testid="stPopoverBody"] {
    background: var(--eth-surface) !important; border: 1px solid var(--eth-border) !important;
}
/* Globos de ayuda (p. ej. la fecha de cada conversación del historial) */
[data-baseweb="tooltip"], [data-baseweb="tooltip"] > div,
[data-testid="stTooltipContent"] {
    background: var(--eth-surface) !important; color: var(--eth-text) !important;
}
[data-testid="stTooltipContent"] * {color: var(--eth-text) !important;}
[data-testid="stPopoverBody"] label, [data-testid="stPopoverBody"] label * {color: var(--eth-muted) !important;}
[data-testid="stMarkdownContainer"] span[class*="Badge"], [data-testid="stChatMessage"] .stMarkdownBadge {
    background: rgba(129,140,248,.18) !important; color: var(--eth-accent) !important;
}
[class*="st-key-fuentes_"] [data-testid="stPopover"] button[kind="tertiary"] {
    background: transparent !important; border: 1px dashed var(--eth-border) !important;
}
[data-testid="stPopoverBody"] blockquote {border-left-color: var(--eth-accent) !important;}
[class*="st-key-valoracion_"] button, [class*="st-key-valoracion_"] button[aria-checked="true"] {
    background: transparent !important; border-color: transparent !important;
}
[class*="st-key-valoracion_"] button[aria-checked="true"] * {color: var(--eth-accent) !important;}
[data-testid="stChatInput"] {box-shadow: 0 6px 24px rgba(0, 0, 0, .35) !important;}
[data-testid="stChatMessage"] code {background: rgba(148,163,184,.15); color: var(--eth-accent);}

/* Botones y controles */
.st-key-historial .stButton button[kind="tertiary"] {
    background: transparent !important; border-color: transparent !important;
}
.st-key-historial .stButton button[kind="tertiary"]:hover {background: rgba(148,163,184,.12) !important;}
/* Conversación abierta: resaltada en índigo, también al tener el foco o al
   pulsarla (si no, Streamlit la pinta de blanco) */
.st-key-historial .stButton button[kind="secondary"],
.st-key-historial .stButton button[kind="secondary"]:focus,
.st-key-historial .stButton button[kind="secondary"]:focus-visible,
.st-key-historial .stButton button[kind="secondary"]:active {
    background: rgba(99, 102, 241, .22) !important;
    border-color: rgba(129, 140, 248, .45) !important;
}
.st-key-historial .stButton button,
.st-key-historial .stButton button * {color: var(--eth-text) !important;}
.st-key-historial .stButton button[kind="tertiary"]:focus,
.st-key-historial .stButton button[kind="tertiary"]:active {background: rgba(148,163,184,.12) !important;}
.st-key-historial [data-testid="stColumn"]:last-child .stButton > button:hover,
.st-key-historial [data-testid="stColumn"]:last-child .stButton > button:hover * {
    color: #F87171 !important; background: rgba(248, 113, 113, .12) !important;
}
.stButton > button:not([kind="primary"]):not([kind="tertiary"]), .stDownloadButton > button,
[data-testid="stPopover"] button,
[data-testid="stButtonGroup"] button {
    background: var(--eth-surface) !important;
    color: var(--eth-text) !important;
    border-color: var(--eth-border) !important;
}
[data-testid="stButtonGroup"] button * {color: var(--eth-muted) !important;}
.stButton > button:hover, .stDownloadButton > button:hover,
[data-testid="stButtonGroup"] button:hover {
    border-color: var(--eth-accent) !important;
    color: var(--eth-accent) !important;
}
[data-testid="stButtonGroup"] button:hover * {color: var(--eth-accent) !important;}
.stButton > button:disabled, .stDownloadButton > button:disabled {opacity: .45;}
[data-testid="stButtonGroup"] button[aria-checked="true"] {
    background: rgba(99, 102, 241, .32) !important;
    border-color: var(--eth-accent) !important;
}
[data-testid="stButtonGroup"] button[aria-checked="true"] * {color: #fff !important;}

/* Entrada de chat */
[data-testid="stChatInput"], [data-testid="stChatInput"] > div {
    background: var(--eth-surface) !important;
    border-color: var(--eth-border) !important;
}
[data-testid="stChatInput"] textarea {color: var(--eth-text) !important; caret-color: var(--eth-text);}
[data-testid="stChatInput"] textarea::placeholder {color: var(--eth-muted) !important;}
[data-testid="stChatInput"] button {background: rgba(148,163,184,.18) !important;}
[data-testid="stChatInput"] button svg {fill: var(--eth-text) !important; color: var(--eth-text) !important;}

/* Desplegables, avisos y fragmentos */
[data-testid="stExpander"] details {
    background: rgba(15, 23, 42, .5) !important;
    border-color: var(--eth-border) !important;
}
[data-testid="stExpander"] summary:hover * {color: var(--eth-accent) !important;}
[data-testid="stAlert"] {background: rgba(148,163,184,.12) !important;}
[data-testid="stSidebar"] .eth-doc {border-color: var(--eth-border);}
[data-testid="stSidebar"] .eth-doc span.n {background: rgba(129,140,248,.18); color: var(--eth-accent);}
[data-testid="stSpinner"] * {color: var(--eth-muted) !important;}
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Inicialización
# ---------------------------------------------------------------------------

CARPETA_PUBLICA = Path(__file__).resolve().parent / "static" / "fuentes"


def publicar_pdfs() -> None:
    """Copia los PDF de la base a static/fuentes/, que Streamlit sirve en
    /app/static/fuentes/, para que cada cita abra el documento original."""
    try:
        CARPETA_PUBLICA.mkdir(parents=True, exist_ok=True)
        for pdf in Path(config.CARPETA_FUENTES).glob("*.pdf"):
            destino = CARPETA_PUBLICA / pdf.name
            if not destino.exists() or destino.stat().st_size != pdf.stat().st_size:
                shutil.copy2(pdf, destino)
    except OSError:  # sin permisos de escritura: las citas se ven igual, sin enlace
        log.warning("no se pudieron publicar los PDF", exc_info=True)


VISOR_PDF = Path(__file__).resolve().parent / "static" / "pdfjs" / "web" / "viewer.html"
PALABRAS_RESALTADAS = 80


def enlace_fuente(f) -> str | None:
    """Enlace al PDF original en la página del fragmento (o None).

    Con el visor PDF.js incluido en static/pdfjs/, el enlace lleva también el
    texto del fragmento y el visor lo resalta (ver static/pdfjs/web/ethicai.mjs);
    sin él, abre el PDF en el visor del navegador, en la página citada."""
    if not f.archivo or not (CARPETA_PUBLICA / f.archivo).exists():
        return None
    pagina = f"page={f.pagina}" if f.pagina else ""
    if VISOR_PDF.exists():
        # Hasta 80 palabras: resalta un tramo largo sin enlaces de varios KB
        cita = "cita=" + quote(" ".join(f.texto.split()[:PALABRAS_RESALTADAS]), safe="")
        ancla = "&".join(x for x in (pagina, "pagemode=none", cita) if x)  # sin barra lateral
        return f"app/static/pdfjs/web/viewer.html?file=../../fuentes/{quote(f.archivo)}#{ancla}"
    return f"app/static/fuentes/{quote(f.archivo)}" + (f"#{pagina}" if pagina else "")


def version_codigo() -> str:
    """Marca del código y del índice en disco (fecha de modificación más reciente).

    Streamlit Cloud baja cada push sin reiniciar el proceso, y
    st.cache_resource conservaría el asistente anterior (índice, prompts)
    hasta un reinicio manual. Con esta marca como argumento, un cambio en
    ethicai/ o en data/indice/ crea un asistente nuevo.
    """
    raiz = Path(__file__).resolve().parent
    archivos = [*(raiz / "ethicai").glob("*.py"), *config.CARPETA_INDICE.glob("*"),
                config.CARPETA_FUENTES / "catalogo.json"]
    return str(max((f.stat().st_mtime_ns for f in archivos if f.is_file()), default=0))


@st.cache_resource(show_spinner=False, max_entries=1)
def cargar_asistente(version: str) -> Asistente:
    """version solo distingue la caché (ver version_codigo)."""
    cliente = ClienteGemini()
    indice = Indice.construir(config.CARPETA_FUENTES, config.CARPETA_INDICE, cliente)
    publicar_pdfs()
    return Asistente(cliente, indice)


def estado_inicial() -> None:
    # Los mensajes fijos se guardan por clave ("i18n") y se traducen al
    # mostrarlos, así cambian de idioma junto con la interfaz.
    st.session_state.mensajes = [{"role": "assistant", "i18n": ["saludo"]}]
    st.session_state.ultima = None          # última Respuesta de análisis
    st.session_state.caso_pendiente = None  # caso que espera aclaración
    st.session_state.ejemplos = None        # clave de la opción con ejemplos visibles
    st.session_state.menu = True            # mostrar las cuatro opciones
    st.session_state.entrada = None         # consulta enviada por un botón
    st.session_state.perspectiva = None     # perspectiva elegida
    st.session_state.conv_id = historial.nuevo_id()  # conversación actual en el historial
    st.session_state.ver_original = False   # mostrar respuestas sin su traducción


def texto_mensaje(m: dict) -> str:
    """Contenido visible de un mensaje en el idioma actual."""
    if "i18n" not in m:
        # Respuesta del modelo traducida a este idioma (ver traducir_conversacion)
        traduccion = m.get("traducciones", {}).get(L)
        if traduccion and not st.session_state.get("ver_original"):
            return traduccion
        return m["content"]
    clave, *sub = m["i18n"]
    valor = t(clave, L)
    for s in sub:
        valor = valor[s]
    if "{documentos}" in valor:  # "Consultar códigos": los documentos del índice
        valor = valor.replace("{documentos}", lista_documentos())
    return valor


def lista_documentos() -> str:
    """Los documentos de la base, uno por línea, en el idioma actual."""
    return "\n".join(f"- {nombre_documento(doc, L)}" for doc in asistente.indice.resumen())


if "mensajes" not in st.session_state:
    estado_inicial()
if "conversaciones" not in st.session_state:
    st.session_state.conversaciones = {}      # id -> conversación (ver ethicai/historial.py)
    st.session_state.historial_cargado = False
    st.session_state.propias = set()          # conversaciones que tocó esta pestaña
    st.session_state.borrados = set()         # conversaciones que borró esta pestaña
    st.session_state.vaciar = None            # marca de "borrar todo el historial"
    st.session_state.leido_previo = None      # último contenido leído del navegador

try:
    with st.spinner(t("cargando", L)):
        asistente = cargar_asistente(version_codigo())
except ErrorModelo:
    log.exception("no se pudo iniciar el asistente")
    st.error(t("error_clave", L))
    st.stop()
except FileNotFoundError:
    log.exception("faltan las fuentes")
    st.error(t("error_fuentes", L))
    st.stop()


# ---------------------------------------------------------------------------
# Cabecera
# ---------------------------------------------------------------------------

# La entrada se lee antes de dibujar la página (st.chat_input queda fijo
# abajo igualmente): así se sabe si hay que mostrar la bienvenida o la
# respuesta en curso, y no se dibujan botones mientras se genera.
escrito = st.chat_input(t("placeholder", L), max_chars=config.MAX_CARACTERES)
escrito = (escrito or "").strip() or None  # un mensaje solo con espacios se ignora
consulta = escrito or st.session_state.entrada
st.session_state.entrada = None
ocupado = bool(consulta or st.session_state.perspectiva)
# Pantalla de bienvenida: conversación vacía y sin nada en curso
BIENVENIDA = (st.session_state.menu and not ocupado
              and not historial.tiene_contenido(st.session_state.mensajes))

with st.container(key="barra", horizontal=True, vertical_alignment="center",
                  horizontal_alignment="distribute"):
    st.markdown(f"""
<div class="eth-marca"><div class="eth-logo">⚖️</div>
<div><b>EthicAI</b><small>{t("subtitulo", L)}</small></div></div>
""", unsafe_allow_html=True, width="stretch")
    with st.popover(t("ajustes", L), icon=":material/tune:", width="content"):
        st.segmented_control(
            t("idioma", L), options=list(IDIOMAS), format_func=IDIOMAS.get,
            default=L, key="selector_idioma", on_change=cambiar_idioma,
        )
        st.segmented_control(
            t("tema", L), options=["claro", "oscuro"],
            format_func=lambda k: f":material/{'light_mode' if k == 'claro' else 'dark_mode'}: {t(k, L)}",
            default=st.session_state.tema, key="selector_tema", on_change=cambiar_tema,
        )

if BIENVENIDA:
    st.markdown(f"""
<div class="eth-bienvenida">
  <span class="eth-badge">{t("insignia", L)}</span>
  <h1>{t("bienvenida_titulo", L)}</h1>
  <p>{t("bienvenida_texto", L)}</p>
</div>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Barra lateral
# ---------------------------------------------------------------------------

# Guardar en PDF: el navegador imprime la conversación (con "Guardar como
# PDF" como destino) desde un marco oculto; no hace falta otra librería
guardar_pdf = st.components.v2.component(
    "ethicai_guardar_pdf",
    html='<button type="button"><span class="ic">picture_as_pdf</span><span class="tx"></span></button>',
    css="""
button {all: unset; box-sizing: border-box; cursor: pointer; width: 100%;
        display: flex; align-items: center; justify-content: center; gap: 8px;
        padding: 7px 12px; border-radius: 8px; font-size: 15px; line-height: 1.4;
        font-family: "Source Sans", "Source Sans Pro", system-ui, sans-serif;
        border: 1px solid rgba(49, 51, 63, .2); background: transparent;}
button:hover {border-color: #3B5BDB; color: #3B5BDB;}
button:focus-visible {outline: 2px solid #3B5BDB; outline-offset: 2px;}
button.oscuro {color: #E2E8F0; border-color: rgba(148,163,184,.35);}
button.oscuro:hover {color: #A5B4FC; border-color: #A5B4FC;}
.ic {font-family: 'Material Symbols Rounded'; font-size: 20px; line-height: 1;}
""",
    js="""
export default function(component) {
    const { data, parentElement } = component;
    const btn = parentElement.querySelector("button");
    btn.querySelector(".tx").textContent = data.etiqueta;
    btn.classList.toggle("oscuro", !!data.oscuro);
    btn.onclick = () => {
        const marco = document.createElement("iframe");
        marco.setAttribute("aria-hidden", "true");
        marco.style.cssText = "position:fixed;width:0;height:0;border:0;right:0;bottom:0";
        marco.srcdoc = data.html;
        marco.onload = () => {
            marco.contentWindow.focus();
            marco.contentWindow.print();
            setTimeout(() => marco.remove(), 60000);
        };
        document.body.appendChild(marco);
    };
}
""",
)


def md_a_html(texto: str) -> str:
    """Markdown sencillo de las respuestas (párrafos, listas, negrita,
    cursiva y títulos) a HTML para imprimir. Todo se escapa antes."""
    def linea(x: str) -> str:
        x = html.escape(x)
        x = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", x)
        x = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", x)
        return re.sub(r"\[([^\]]+)\]", r'<span class="cita">[\1]</span>', x)

    partes, lista = [], None
    for crudo in texto.split("\n"):
        x = crudo.strip()
        viñeta = re.match(r"^([-*•]|\d+[.)])\s+(.*)", x)
        if viñeta:
            tipo = "ol" if viñeta.group(1)[0].isdigit() else "ul"
            if lista != tipo:
                if lista:
                    partes.append(f"</{lista}>")
                partes.append(f"<{tipo}>")
                lista = tipo
            partes.append(f"<li>{linea(viñeta.group(2))}</li>")
            continue
        if lista:
            partes.append(f"</{lista}>")
            lista = None
        if not x:
            continue
        titulo = re.match(r"^(#{1,4})\s+(.*)", x)
        if titulo:
            partes.append(f"<h3>{linea(titulo.group(2))}</h3>")
        else:
            partes.append(f"<p>{linea(x)}</p>")
    if lista:
        partes.append(f"</{lista}>")
    return "\n".join(partes)


def fragmentos_por_cita() -> dict:
    """Fragmento de cada etiqueta, para anexar el texto citado al PDF."""
    indice = asistente.indice
    if not hasattr(indice, "_por_cita"):
        indice._por_cita = {citas.clave(f.etiqueta): f for f in indice.fragmentos}
    return indice._por_cita


def exportar_html() -> str:
    """La conversación como página lista para imprimir o guardar en PDF:
    cada respuesta con el texto de las citas que usa, su documento y su página."""
    por_cita = fragmentos_por_cita()
    bloques = []
    for m in st.session_state.mensajes:
        if m.get("i18n") == ["saludo"]:   # el saludo inicial no aporta al documento
            continue
        texto = texto_mensaje(m)
        if m["role"] == "user":
            bloques.append(f'<div class="pregunta"><b>{html.escape(t("tu", L))}</b>'
                           f'<p>{html.escape(texto)}</p></div>')
            continue
        citadas = []
        for c in citas.citas_usadas(texto):
            f = por_cita.get(citas.clave(c))
            if f and f not in citadas:
                citadas.append(f)
        anexo = "".join(
            f'<li><b>{html.escape(etiqueta_visible(f.etiqueta, L))}</b>'
            f' — {html.escape(nombre_documento(f.documento, L))}'
            + (f', {html.escape(t("pagina", L))} {f.pagina}' if f.pagina else "")
            + f'<blockquote>{html.escape(f.texto)}</blockquote></li>'
            for f in citadas)
        bloques.append(
            f'<div class="respuesta"><b>EthicAI</b>{md_a_html(texto)}'
            + (f'<div class="citas"><h4>{html.escape(t("textos_citados", L))}</h4>'
               f'<ol>{anexo}</ol></div>' if anexo else "") + "</div>")
    fecha = datetime.now().strftime("%Y-%m-%d %H:%M")
    return f"""<!DOCTYPE html><html lang="{L}"><head><meta charset="utf-8">
<title>EthicAI — {fecha}</title><style>
@page {{margin: 18mm 16mm;}}
body {{font-family: "Segoe UI", system-ui, -apple-system, sans-serif; color: #0F172A;
      font-size: 11pt; line-height: 1.5;}}
header {{display: flex; justify-content: space-between; align-items: baseline;
        border-bottom: 2px solid #3B5BDB; padding-bottom: 6px; margin-bottom: 14px;}}
header h1 {{font-size: 18pt; margin: 0; color: #1E3A8A;}}
header span {{color: #475569; font-size: 9.5pt;}}
.pregunta {{background: #EEF2FF; border-radius: 8px; padding: 8px 12px; margin: 14px 0 8px;
           break-inside: avoid;}}
.pregunta p {{margin: 4px 0 0;}}
.respuesta {{margin: 6px 0 14px;}}
.respuesta > b, .pregunta > b {{font-size: 9pt; text-transform: uppercase; letter-spacing: .04em;
                               color: #475569;}}
.cita {{color: #1E3A8A; font-weight: 600; white-space: nowrap;}}
h3 {{font-size: 12pt; margin: 12px 0 4px;}}
.citas {{border-top: 1px solid #CBD5E1; margin-top: 10px; padding-top: 4px; font-size: 9.5pt;}}
.citas h4 {{font-size: 9.5pt; margin: 4px 0; color: #475569; text-transform: uppercase;}}
.citas li {{margin-bottom: 6px; break-inside: avoid;}}
blockquote {{margin: 3px 0 0; padding: 4px 10px; border-left: 3px solid #3B5BDB;
            background: #F8FAFC; color: #334155;}}
footer {{margin-top: 18px; border-top: 1px solid #CBD5E1; padding-top: 6px;
        font-size: 8.5pt; color: #475569;}}
</style></head><body>
<header><h1>EthicAI</h1><span>{html.escape(t("pdf_subtitulo", L))} · {fecha}</span></header>
{"".join(bloques)}
<footer>{html.escape(t("pdf_pie", L))}</footer>
</body></html>"""


def exportar_markdown() -> str:
    lineas = [f"# EthicAI — {datetime.now():%Y-%m-%d %H:%M}", ""]
    for m in st.session_state.mensajes:
        quien = "EthicAI" if m["role"] == "assistant" else t("tu", L)
        lineas += [f"### {quien}", "", texto_mensaje(m), ""]
    return "\n".join(lineas)


# -- Historial de conversaciones ---------------------------------------------
# Se guarda en el localStorage del navegador mediante un componente mínimo:
# al cargar la página lo lee y lo envía a Python ("cargado"); en cada
# ejecución, Python le pasa el historial actualizado para que lo escriba.

JS_ALMACEN = """
const CLAVE = "ethicai.historial.v1";
const CLAVE_VACIADO = "ethicai.historial.vaciado";
let oyente = null;

function leer() {
    try {
        const v = JSON.parse(window.localStorage.getItem(CLAVE) || "[]");
        return Array.isArray(v) ? v : [];
    } catch (e) { return []; }
}

// En el celular la barra lateral tapa el chat: al elegir una conversación o
// empezar una nueva, se cierra sola
function cerrarBarraEnCelular(evento) {
  if (window.innerWidth >= 768) return;
  const boton = evento.target.closest('[data-testid="stSidebar"] button');
  if (!boton || !boton.closest('[class*="st-key-conv_"], [class*="st-key-nueva"]')) return;
  // El clic recarga la app: se reintenta hasta que la barra quede cerrada
  let intentos = 0;
  const cerrar = () => {
    const barra = document.querySelector('[data-testid="stSidebar"]');
    if (!barra || barra.getBoundingClientRect().right < 40 || ++intentos > 8) return;
    const boton = document.querySelector('[data-testid="stSidebarCollapseButton"] button');
    if (boton) boton.click();
    setTimeout(cerrar, 400);
  };
  setTimeout(cerrar, 300);
}

export default function(component) {
    const { data, setStateValue } = component;
    if (!window.__ethCerrarBarra) {
        window.__ethCerrarBarra = true;
        document.addEventListener("click", cerrarBarraEnCelular, true);
    }
    // App instalable: manifiesto, ícono para iPhone y color de la barra del sistema
    if (!document.querySelector('link[rel="manifest"]')) {
        const agregar = (etiqueta, atributos) => {
            const el = document.createElement(etiqueta);
            Object.entries(atributos).forEach(([k, v]) => el.setAttribute(k, v));
            document.head.appendChild(el);
        };
        agregar("link", {rel: "manifest", href: "app/static/manifest.json"});
        agregar("link", {rel: "apple-touch-icon", href: "app/static/apple-touch-icon.png"});
        agregar("meta", {name: "theme-color", content: "#1E3A8A"});
        agregar("meta", {name: "apple-mobile-web-app-title", content: "EthicAI"});
        agregar("meta", {name: "mobile-web-app-capable", content: "yes"});
    }
    if (!data) return;

    // Si otra pestaña cambia el historial, se le pasa a Python para mostrarlo
    if (oyente) window.removeEventListener("storage", oyente);
    oyente = (e) => { if (e.key === CLAVE) setStateValue("cargado", e.newValue || ""); };
    window.addEventListener("storage", oyente);

    if (data.pedir) {
        let valor = "";
        try { valor = window.localStorage.getItem(CLAVE) || ""; } catch (e) {}
        setStateValue("cargado", valor);
    }
    if (typeof data.guardar !== "string") return;
    try {
        // "Borrar historial" se aplica una sola vez por marca
        if (data.vaciar && window.localStorage.getItem(CLAVE_VACIADO) !== data.vaciar) {
            window.localStorage.removeItem(CLAVE);
            window.localStorage.setItem(CLAVE_VACIADO, data.vaciar);
        }
        // Se fusiona con lo guardado (puede venir de otras pestañas): cada
        // conversación se reemplaza solo por una versión igual o más reciente
        const porId = new Map(leer().map(c => [c.id, c]));
        for (const c of JSON.parse(data.guardar)) {
            const previa = porId.get(c.id);
            if (!previa || (c.fecha || "") >= (previa.fecha || "")) porId.set(c.id, c);
        }
        for (const id of data.borrados || []) porId.delete(id);
        const lista = [...porId.values()]
            .sort((a, b) => (b.fecha || "").localeCompare(a.fecha || ""))
            .slice(0, data.maximo || 30);
        const nuevo = JSON.stringify(lista);
        if (nuevo !== window.localStorage.getItem(CLAVE)) window.localStorage.setItem(CLAVE, nuevo);
    } catch (e) {}
}
"""
almacen_local = st.components.v2.component("ethicai_almacen", js=JS_ALMACEN)


def sincronizar_conversacion() -> None:
    """Copia la conversación actual al historial (si el usuario escribió algo)."""
    mensajes = st.session_state.mensajes
    if not historial.tiene_contenido(mensajes):
        return
    previa = st.session_state.conversaciones.get(st.session_state.conv_id)
    # La fecha solo cambia cuando hay mensajes nuevos, para ordenar por actividad
    fecha = previa["fecha"] if previa and len(previa["mensajes"]) == len(mensajes) else None
    st.session_state.propias.add(st.session_state.conv_id)
    st.session_state.conversaciones[st.session_state.conv_id] = historial.empaquetar(
        st.session_state.conv_id, mensajes, st.session_state.ultima,
        st.session_state.caso_pendiente, L, fecha)


def abrir_conversacion(conv_id: str) -> None:
    c = st.session_state.conversaciones.get(conv_id)
    if not c:
        return
    estado_inicial()
    indice = asistente.indice
    st.session_state.conv_id = conv_id
    st.session_state.mensajes = [historial.restaurar_mensaje(m, indice) for m in c["mensajes"]]
    st.session_state.ultima = historial.restaurar_respuesta(c.get("ultima"), indice)
    st.session_state.caso_pendiente = c.get("caso_pendiente")
    st.session_state.menu = False
    # Si la conversación quedó justo después de elegir una opción, se vuelven
    # a mostrar sus ejemplos
    final = st.session_state.mensajes[-1].get("i18n") or []
    if len(final) == 2 and final[0] == "mensaje_opcion" and final[1] in t("ejemplos", L):
        st.session_state.ejemplos = final[1]


def eliminar_conversacion(conv_id: str) -> None:
    st.session_state.conversaciones.pop(conv_id, None)
    st.session_state.propias.discard(conv_id)
    st.session_state.borrados.add(conv_id)
    if conv_id == st.session_state.conv_id:
        estado_inicial()


def borrar_historial() -> None:
    st.session_state.conversaciones = {}
    st.session_state.propias = set()
    st.session_state.borrados = set()
    st.session_state.vaciar = historial.nuevo_id()
    estado_inicial()


sincronizar_conversacion()

# La conversación abierta queda en la URL (?c=...): si la página se recarga o
# Streamlit abre una sesión nueva tras un corte, se vuelve a la misma
if historial.tiene_contenido(st.session_state.mensajes):
    if st.query_params.get("c") != st.session_state.conv_id:
        st.query_params["c"] = st.session_state.conv_id
elif "c" in st.query_params and st.session_state.historial_cargado:
    del st.query_params["c"]

with st.sidebar:
    cargado = st.session_state.historial_cargado
    # Solo se envían las conversaciones que tocó esta pestaña: el navegador
    # las fusiona con lo guardado, sin pisar lo que hicieron otras pestañas
    propias = {cid: st.session_state.conversaciones[cid] for cid in st.session_state.propias
               if cid in st.session_state.conversaciones}
    almacen = almacen_local(
        key="almacen",
        data={"pedir": not cargado,
              # No se escribe nada hasta haber leído lo guardado
              "guardar": historial.a_json(propias) if cargado else None,
              "borrados": sorted(st.session_state.borrados),
              "vaciar": st.session_state.vaciar,
              "maximo": historial.MAX_CONVERSACIONES},
        on_cargado_change=lambda: None,
    )
    leido = getattr(almacen, "cargado", None)
    if leido is not None and leido != st.session_state.leido_previo:
        # Primera lectura o cambio hecho en otra pestaña
        st.session_state.leido_previo = leido
        st.session_state.conversaciones = historial.fusionar(
            st.session_state.conversaciones, leido,
            st.session_state.propias, st.session_state.borrados)
        if not cargado:
            st.session_state.historial_cargado = True
            pedida = st.query_params.get("c")
            if pedida and pedida in st.session_state.conversaciones:
                abrir_conversacion(pedida)
            st.rerun()

    st.button(t("nueva_conversacion", L), type="primary", icon=":material/edit_square:",
              use_container_width=True, on_click=estado_inicial, key="nueva")

    st.markdown(f"**{t('historial', L)}**")
    grupos = historial.agrupar(st.session_state.conversaciones)
    conversaciones = [c for _, lista in grupos for c in lista]
    with st.container(key="historial"):
        if not conversaciones:
            st.caption(t("sin_historial", L))
        for grupo, lista in grupos:
            st.markdown(f'<div class="eth-grupo">{t(grupo, L)}</div>', unsafe_allow_html=True)
            for c in lista:
                actual = c["id"] == st.session_state.conv_id
                col_titulo, col_borrar = st.columns([6, 1], vertical_alignment="center", gap="small")
                col_titulo.button(
                    historial.limpiar_titulo(c["titulo"]), key=f"conv_{c['id']}", use_container_width=True,
                    type="secondary" if actual else "tertiary", help=c["fecha"].replace("T", " ")[:16],
                    on_click=abrir_conversacion, args=(c["id"],),
                )
                col_borrar.button("✕", key=f"del_{c['id']}", type="tertiary", help=t("eliminar", L),
                                  on_click=eliminar_conversacion, args=(c["id"],))
    if conversaciones:
        st.caption(t("historial_local", L))

    st.markdown("---")
    st.markdown(f"**{t('base_conocimiento', L)}**")
    docs = "".join(
        f'<div class="eth-doc"><span>{nombre_documento(doc, L)}</span>'
        f'<span class="n">{n} {t("fragmentos", L)}</span></div>'
        for doc, n in asistente.indice.resumen().items()
    )
    st.markdown(docs, unsafe_allow_html=True)
    if len(st.session_state.mensajes) >= 2:
        guardar_pdf(key="guardar_pdf", data={
            "html": exportar_html(), "etiqueta": t("guardar_pdf", L),
            "oscuro": OSCURO})
    st.download_button(
        t("descargar", L), data=exportar_markdown(), file_name=t("nombre_archivo", L),
        mime="text/markdown", use_container_width=True, icon=":material/download:",
        disabled=len(st.session_state.mensajes) < 2,
    )
    if conversaciones:
        with st.popover(t("borrar_historial", L), icon=":material/delete:",
                        use_container_width=True):
            st.caption(t("confirmar_borrado", L))
            st.button(t("si_borrar", L), on_click=borrar_historial, use_container_width=True)
    with st.popover(t("acerca", L), icon=":material/info:", use_container_width=True):
        st.markdown(t("acerca_texto", L, fecha=fecha_legible(config.FECHA_CORPUS, L),
                      documentos=lista_documentos()))
        if getattr(asistente.cliente, "externo", None) is not None:
            clave = "acerca_externo_clasifica" if config.CLASIFICAR_CON_EXTERNO else "acerca_externo"
            st.markdown(t(clave, L, proveedor=config.EXTERNO_NOMBRE))
    st.caption(t("aviso", L))
    st.markdown(f'<div class="eth-creditos">{t("creditos", L)}</div>', unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Historial
# ---------------------------------------------------------------------------

# Respuestas generadas por el modelo que llevan acciones (copiar, valorar)
TIPOS_CON_ACCIONES = {"analisis", "conversacion", "sin_respaldo"}


def resaltar_citas(texto: str) -> str:
    """Convierte las citas [SPJ, ...] en insignias de Markdown de Streamlit.

    No usa HTML: el texto viene del modelo y así no puede inyectar nada."""
    def reemplazar(m):
        partes = [p.strip() for p in m.group(1).split(";")]
        if not all(citas.parece_cita(p) for p in partes):
            return m.group(0)  # corchetes que no son citas se dejan igual
        return " ".join(f":blue-badge[{etiqueta_visible(p, L)}]" for p in partes)
    return citas.PATRON_CITA.sub(reemplazar, citas.sin_codigo(texto))


def mostrar_fuentes(fragmentos, texto: str, i: int) -> None:
    """Fuentes como etiquetas que se abren para leer el texto original.
    Primero las citadas en la respuesta."""
    usadas = {c.lower() for c in citas.citas_usadas(texto)}
    ordenados = sorted(fragmentos, key=lambda r: r.fragmento.etiqueta.lower() not in usadas)
    st.markdown(f'<div class="eth-seccion">{t("fuentes", L)}</div>', unsafe_allow_html=True)
    with st.container(key=f"fuentes_{i}", horizontal=True, gap="small"):
        for r in ordenados:
            f = r.fragmento
            citada = f.etiqueta.lower() in usadas
            with st.popover(etiqueta_visible(f.etiqueta, L),
                            icon=":material/format_quote:" if citada else ":material/menu_book:",
                            type="secondary" if citada else "tertiary", width="content"):
                st.markdown(f"**{nombre_documento(f.documento, L)}**  \n{f.apartado}")
                ficha = asistente.indice.ficha(f)
                datos = catalogo.descripcion(ficha)
                st.caption(" · ".join(x for x in (
                    datos, t("citada" if citada else "consultada", L),
                    f"{t('similitud', L)} {r.similitud:.2f}") if x))
                st.markdown(f"> {f.texto}")
                enlace = enlace_fuente(f)
                if enlace:
                    st.markdown(f":material/open_in_new: [{texto_enlace(f)}]({enlace})")
        mostrar_panel_citas(fragmentos, i)


def texto_enlace(f) -> str:
    return t("abrir_pagina", L, p=f.pagina) if f.pagina else t("abrir_documento", L)


def mostrar_panel_citas(fragmentos, i: int) -> None:
    """Hace clicables las citas dentro de la respuesta: cada una abre a un
    lado el texto citado y el enlace a su página en el documento original."""
    ident = f"{st.session_state.conv_id}_{i}"
    datos = {"id": ident, "citas": {},
             "textos": {"ver": t("ver_cita", L), "cerrar": t("cerrar_cita", L)}}
    for r in fragmentos:
        f = r.fragmento
        enlace = enlace_fuente(f)
        datos["citas"][citas.clave(etiqueta_visible(f.etiqueta, L))] = {
            "documento": nombre_documento(f.documento, L),
            "meta": catalogo.descripcion(asistente.indice.ficha(f)),
            "texto": f.texto,
            "enlace": enlace,
            "texto_enlace": texto_enlace(f) if enlace else None,
        }
    panel_citas(key=f"panel_{ident}", data=datos, width="content")


# Panel lateral de citas. Un solo panel para toda la página: cada respuesta
# registra sus citas y un único gestor de eventos abre el panel al pulsar una
# insignia. Los textos se insertan con textContent (nunca como HTML).
panel_citas = st.components.v2.component(
    "ethicai_panel_citas",
    html="<span hidden></span>",
    js=r"""
const CSS = `
.stMarkdownBadge[data-eth-cita] {cursor: pointer; transition: filter .15s;}
.stMarkdownBadge[data-eth-cita]:hover {filter: brightness(.93); text-decoration: underline;}
.stMarkdownBadge[data-eth-cita]:focus-visible,
.stMarkdownBadge.eth-cita-sel {outline: 2px solid var(--eth-foco, #3B5BDB); outline-offset: 2px;}
.eth-panel {position: fixed; top: 0; right: 0; bottom: 0; width: min(420px, 92vw);
  z-index: 1000001; box-sizing: border-box; padding: 20px 22px;
  display: flex; flex-direction: column; gap: 12px;
  background: var(--eth-panel, #FFFFFF); color: var(--eth-text, #0F172A);
  border-left: 1px solid var(--eth-border, #E2E8F0);
  box-shadow: -8px 0 24px rgba(15, 23, 42, .12);
  font-family: "Source Sans", "Source Sans Pro", system-ui, sans-serif;  /* la del resto de la app */
  transform: translateX(100%); visibility: hidden;
  transition: transform .22s ease, visibility 0s linear .22s;}
.eth-panel.abierto {transform: none; visibility: visible; transition: transform .22s ease;}
.eth-panel-cab {display: flex; align-items: flex-start; justify-content: space-between; gap: 12px;}
.eth-panel-doc, .eth-panel-meta {font-size: .8rem; color: var(--eth-muted, #475569);}
.eth-panel h2 {font-size: 1.05rem; font-weight: 600; line-height: 1.35;
  margin: 2px 0 0; padding: 0; color: inherit;}
.eth-panel-cerrar {all: unset; cursor: pointer; flex: none; display: grid; place-items: center;
  width: 32px; height: 32px; border-radius: 8px; color: inherit;}
.eth-panel-cerrar:hover {background: rgba(128, 128, 128, .14);}
.eth-panel-cerrar:focus-visible, .eth-panel-enlace:focus-visible {
  outline: 2px solid var(--eth-foco, #3B5BDB); outline-offset: 2px;}
.eth-panel-texto {margin: 0; padding: 12px 14px; min-height: 0; overflow-y: auto;
  border-left: 3px solid var(--eth-accent, #1E3A8A); border-radius: 0 8px 8px 0;
  background: var(--eth-surface, #F8FAFC); line-height: 1.6; font-size: .95rem;
  white-space: pre-wrap;}
.eth-panel-enlace {display: inline-flex; align-items: center; gap: 6px; font-weight: 500;
  color: var(--eth-accent, #1E3A8A); text-decoration: none;}
.eth-panel-enlace:hover {text-decoration: underline;}
.eth-panel-enlace[hidden] {display: none;}
.eth-panel .ic {font-family: 'Material Symbols Rounded'; font-size: 20px; line-height: 1;
  font-weight: normal;}
@media (max-width: 640px) {
  .eth-panel {top: auto; left: 0; width: auto; max-height: 75vh; border-left: 0;
    border-top: 1px solid var(--eth-border, #E2E8F0); border-radius: 16px 16px 0 0;
    box-shadow: 0 -8px 24px rgba(15, 23, 42, .15); transform: translateY(100%);}
}
@media (prefers-reduced-motion: reduce) {.eth-panel, .eth-panel.abierto {transition: none;}}
`;

const MENSAJE = '[data-testid="stChatMessage"]';

// Igual que citas.clave() en Python: sin tildes, en minúsculas y sin espacios de más
function normalizar(texto) {
  return texto.normalize("NFKD").replace(/\p{M}/gu, "").toLowerCase()
    .replace(/\s+/g, " ").replace(/^[ .]+|[ .]+$/g, "");
}

function datosDe(insignia) {
  const anfitrion = insignia.closest(MENSAJE)?.querySelector("[data-eth-citas]");
  const datos = anfitrion && window.__ethCitas[anfitrion.dataset.ethCitas];
  return datos && datos.citas[insignia.dataset.ethCita];
}

function decorar() {
  const textos = window.__ethCitasTextos || {};
  for (const anfitrion of document.querySelectorAll("[data-eth-citas]")) {
    const datos = window.__ethCitas[anfitrion.dataset.ethCitas];
    const mensaje = anfitrion.closest(MENSAJE);
    if (!datos || !mensaje) continue;
    for (const b of mensaje.querySelectorAll(".stMarkdownBadge")) {
      const clave = normalizar(b.textContent);
      if (!datos.citas[clave]) continue;
      b.dataset.ethCita = clave;
      b.setAttribute("role", "button");
      b.setAttribute("aria-haspopup", "dialog");
      b.tabIndex = 0;
      b.title = textos.ver || "";
    }
  }
}

function instalar() {
  if (window.__ethCitasPanel) return;
  const estilo = document.createElement("style");
  estilo.textContent = CSS;
  document.head.appendChild(estilo);

  const panel = document.createElement("aside");
  panel.className = "eth-panel";
  panel.setAttribute("role", "dialog");
  panel.setAttribute("aria-modal", "false");
  panel.setAttribute("aria-labelledby", "eth-panel-titulo");
  panel.innerHTML = `
    <div class="eth-panel-cab">
      <div><div class="eth-panel-doc"></div><h2 id="eth-panel-titulo"></h2></div>
      <button type="button" class="eth-panel-cerrar"><span class="ic" aria-hidden="true">close</span></button>
    </div>
    <div class="eth-panel-meta"></div>
    <blockquote class="eth-panel-texto"></blockquote>
    <a class="eth-panel-enlace" target="_blank" rel="noopener">
      <span class="ic" aria-hidden="true">open_in_new</span><span></span></a>`;
  document.body.appendChild(panel);
  const $ = (s) => panel.querySelector(s);
  let actual = null;  // insignia cuyo texto se está mostrando

  function abrir(insignia) {
    const c = datosDe(insignia);
    if (!c) return;
    actual?.classList.remove("eth-cita-sel");
    actual = insignia;
    insignia.classList.add("eth-cita-sel");
    $("h2").textContent = insignia.textContent;
    $(".eth-panel-doc").textContent = c.documento;
    $(".eth-panel-meta").textContent = c.meta || "";
    $(".eth-panel-texto").textContent = c.texto;
    $(".eth-panel-texto").scrollTop = 0;
    const enlace = $(".eth-panel-enlace");
    enlace.hidden = !c.enlace;
    if (c.enlace) {
      enlace.setAttribute("href", c.enlace);
      enlace.lastElementChild.textContent = c.texto_enlace;
    }
    const cerrarBtn = $(".eth-panel-cerrar");
    cerrarBtn.setAttribute("aria-label", (window.__ethCitasTextos || {}).cerrar || "Cerrar");
    panel.classList.add("abierto");
    cerrarBtn.focus({preventScroll: true});
  }

  function cerrar() {
    if (!panel.classList.contains("abierto")) return;
    panel.classList.remove("abierto");
    const volver = panel.contains(document.activeElement) && actual?.isConnected;
    actual?.classList.remove("eth-cita-sel");
    if (volver) actual.focus({preventScroll: true});
    actual = null;
  }

  $(".eth-panel-cerrar").addEventListener("click", cerrar);
  document.addEventListener("click", (e) => {
    if (panel.contains(e.target)) return;
    const insignia = e.target.closest?.(".stMarkdownBadge[data-eth-cita]");
    if (insignia) abrir(insignia); else cerrar();
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") return cerrar();
    const insignia = e.target.closest?.(".stMarkdownBadge[data-eth-cita]");
    if (insignia && (e.key === "Enter" || e.key === " ")) {
      e.preventDefault();
      abrir(insignia);
    }
  });
  // Streamlit vuelve a dibujar las respuestas: se marcan de nuevo las insignias
  let pendiente = false;
  new MutationObserver(() => {
    if (pendiente) return;
    pendiente = true;
    requestAnimationFrame(() => { pendiente = false; decorar(); });
  }).observe(document.body, {childList: true, subtree: true});
  window.__ethCitasPanel = panel;
}

export default function(component) {
  const { data, parentElement } = component;
  const anfitrion = parentElement.getRootNode().host || parentElement;
  window.__ethCitas = window.__ethCitas || {};
  window.__ethCitas[data.id] = data;
  window.__ethCitasTextos = data.textos;
  anfitrion.dataset.ethCitas = data.id;
  instalar();
  decorar();
}
""",
)


# Botón de copiar: componente mínimo con el portapapeles del navegador
copiar = st.components.v2.component(
    "ethicai_copiar",
    html='<button type="button"><span class="ic">content_copy</span></button>',
    css="""
button {all: unset; cursor: pointer; display: grid; place-items: center;
        width: 30px; height: 30px; border-radius: 8px; opacity: .55;}
button:hover {opacity: 1; background: rgba(128,128,128,.14);}
.ic {font-family: 'Material Symbols Rounded'; font-size: 18px; line-height: 1;}
""",
    js="""
export default function(component) {
    const { data, parentElement } = component;
    const btn = parentElement.querySelector("button");
    const icono = btn.querySelector(".ic");
    btn.style.color = data.color;
    btn.title = data.etiqueta;
    btn.onclick = async () => {
        try {
            await navigator.clipboard.writeText(data.texto);
        } catch (e) {
            const area = document.createElement("textarea");
            area.value = data.texto; document.body.appendChild(area);
            area.select(); document.execCommand("copy"); area.remove();
        }
        icono.textContent = "check"; btn.title = data.copiado;
        setTimeout(() => { icono.textContent = "content_copy"; btn.title = data.etiqueta; }, 1500);
    };
}
""",
)


def guardar_valoracion(i: int, clave: str) -> None:
    # Se guarda en el mensaje, así queda también en el historial del navegador
    st.session_state.mensajes[i]["valoracion"] = st.session_state.get(clave)


def mostrar_acciones(i: int, m: dict) -> None:
    base = f"{st.session_state.conv_id}_{i}"
    with st.container(key=f"acciones_{base}", horizontal=True, gap="small",
                      vertical_alignment="center"):
        copiar(key=f"copiar_{base}", width="content", data={
            "texto": texto_mensaje(m), "etiqueta": t("copiar", L), "copiado": t("copiado", L),
            "color": "#E2E8F0" if OSCURO else "#334155"})
        clave = f"valoracion_{base}"
        st.feedback("thumbs", key=clave, default=m.get("valoracion"),
                    on_change=guardar_valoracion, args=(i, clave))


def idioma_de(m: dict) -> str:
    """Idioma en que el modelo escribió una respuesta (las antiguas no lo guardaban)."""
    return m.get("idioma") or detectar_idioma(m["content"])


def en_otro_idioma(m: dict) -> bool:
    return (m["role"] == "assistant" and "i18n" not in m and bool(m.get("content"))
            and idioma_de(m) != L)


def traducir_conversacion() -> None:
    """Traduce al idioma actual las respuestas del modelo escritas en otro.
    Las citas deben quedar intactas: si el modelo las altera, no se usa esa
    traducción. Las traducciones se guardan en el mensaje (y en el historial)."""
    fallos = 0
    for m in st.session_state.mensajes:
        if not en_otro_idioma(m) or L in m.get("traducciones", {}):
            continue
        try:
            traduccion = asistente.cliente.generar(prompts.sistema_traduccion(L), m["content"],
                                                   0.0, modelo=config.MODELO_CLASIFICADOR)
        except Exception as e:  # sin cuota o sin conexión: se avisa y se puede reintentar
            log.warning("no se pudo traducir: %s", e)
            fallos += 1
            continue
        originales = {c.lower() for c in citas.citas_usadas(m["content"])}
        if not traduccion or not originales <= {c.lower() for c in citas.citas_usadas(traduccion)}:
            fallos += 1
            continue
        m.setdefault("traducciones", {})[L] = traduccion
    st.session_state.ver_original = False
    if fallos:
        st.toast(t("error_traducir", L), icon=":material/translate:")


def mostrar_aviso_idioma() -> None:
    """Debajo del último mensaje: si hay respuestas escritas en otro idioma,
    ofrece traducirlas (no se hace solo, para no gastar cuota sin pedirlo)."""
    respuestas = [m for m in st.session_state.mensajes if en_otro_idioma(m)]
    if not respuestas:
        return
    pendientes = [m for m in respuestas if L not in m.get("traducciones", {})]
    with st.container(key="aviso_idioma", horizontal=True, vertical_alignment="center", gap="small"):
        if pendientes:
            st.caption(f":material/translate: {t('otro_idioma', L)}")
            if st.button(t("traducir", L), key="traducir", type="tertiary"):
                with st.spinner(t("traduciendo", L)):
                    traducir_conversacion()
                st.rerun()
        else:
            st.caption(f":material/translate: {t('traducida', L)}")
            ver = st.session_state.get("ver_original")
            if st.button(t("ver_traduccion" if ver else "ver_original", L), key="ver_original_btn",
                         type="tertiary"):
                st.session_state.ver_original = not ver
                st.rerun()


for i, m in enumerate(st.session_state.mensajes):
    if m.get("i18n") == ["saludo"]:
        continue  # la pantalla de bienvenida hace de saludo
    with st.chat_message(m["role"], avatar=AVATAR[m["role"]]):
        texto = texto_mensaje(m)
        st.markdown(resaltar_citas(texto) if m["role"] == "assistant" else texto)
        if m.get("citas_eliminadas"):
            st.warning(t("citas_eliminadas", L, c=", ".join(m["citas_eliminadas"])))
        if m.get("fragmentos"):
            mostrar_fuentes(m["fragmentos"], texto, i)
        if m["role"] == "assistant" and m.get("tipo") in TIPOS_CON_ACCIONES:
            mostrar_acciones(i, m)

mostrar_aviso_idioma()


# ---------------------------------------------------------------------------
# Entrada del usuario
# ---------------------------------------------------------------------------
# El chat siempre está abierto: se puede escribir en cualquier momento, sin
# usar las opciones. La entrada se lee al principio (ver la cabecera).


# ---------------------------------------------------------------------------
# Botones de navegación (atajos opcionales)
# ---------------------------------------------------------------------------

def elegir_opcion(clave: str) -> None:
    st.session_state.menu = False
    st.session_state.mensajes.append({"role": "user", "i18n": ["opciones", clave]})
    st.session_state.mensajes.append({"role": "assistant", "i18n": ["mensaje_opcion", clave]})
    st.session_state.ejemplos = clave if clave in t("ejemplos", L) else None


if not ocupado:
    if st.session_state.menu:
        with st.container(key="menu"):
            cols = st.columns(2)
            descripciones = t("opciones_desc", L)
            for i, (clave, etiqueta) in enumerate(t("opciones", L).items()):
                if cols[i % 2].button(f":material/{ICONOS[clave]}: {etiqueta}\n\n{descripciones[clave]}",
                                      key=f"op_{clave}", use_container_width=True):
                    elegir_opcion(clave)
                    st.rerun()

    if BIENVENIDA:
        st.markdown(f'<div class="eth-seccion" style="text-align:center">'
                    f'{t("sugerencias_titulo", L)}</div>', unsafe_allow_html=True)
        with st.container(key="sugerencias", horizontal=True):
            for i, pregunta in enumerate(t("sugerencias", L)):
                if st.button(pregunta, key=f"su_{i}", width="content"):
                    st.session_state.entrada = pregunta
                    st.rerun()

    if st.session_state.ejemplos:
        with st.container(key="ejemplos"):
            for i, ejemplo in enumerate(t("ejemplos", L)[st.session_state.ejemplos]):
                if st.button(ejemplo, key=f"ej_{i}", icon=":material/chat_bubble:",
                             use_container_width=True):
                    st.session_state.entrada = ejemplo
                    st.session_state.ejemplos = None
                    st.rerun()

    if st.session_state.ultima is not None:
        st.markdown(f'<div class="eth-seccion">{t("profundizar", L)}</div>',
                    unsafe_allow_html=True)
        with st.container(key="perspectivas", horizontal=True, gap="small"):
            for clave, (nombre, _) in prompts.perspectivas(L).items():
                if st.button(nombre, key=f"pe_{clave}", width="content",
                             icon=f":material/{ICONOS_PERSPECTIVA.get(clave, 'psychology')}:"):
                    st.session_state.perspectiva = clave
                    st.rerun()

    # Para cambiar de tema dentro del mismo chat: los cuatro temas como botones
    # compactos debajo de la respuesta (sin el paso intermedio de "Nueva
    # consulta"). Para empezar de cero está "Nueva conversación" en la barra.
    if (len(st.session_state.mensajes) > 2 and not st.session_state.menu
            and not st.session_state.ejemplos):
        st.markdown(f'<div class="eth-seccion">{t("otro_tema", L)}</div>',
                    unsafe_allow_html=True)
        with st.container(key="temas", horizontal=True, gap="small"):
            for clave, etiqueta in t("opciones", L).items():
                if st.button(etiqueta, key=f"te_{clave}", width="content",
                             icon=f":material/{ICONOS[clave]}:"):
                    # Tema nuevo: se cierra el caso anterior
                    st.session_state.update(ultima=None, caso_pendiente=None)
                    elegir_opcion(clave)
                    st.rerun()


# ---------------------------------------------------------------------------
# Procesamiento
# ---------------------------------------------------------------------------

def guardar_respuesta(r) -> None:
    mensaje = {"role": "assistant", "content": r.texto, "tipo": r.tipo, "idioma": L}
    if r.fragmentos and r.tipo in ("analisis", "conversacion"):
        mensaje["fragmentos"] = r.fragmentos
    if r.citas_eliminadas:
        mensaje["citas_eliminadas"] = r.citas_eliminadas
    st.session_state.mensajes.append(mensaje)
    st.session_state.caso_pendiente = r.caso if r.tipo == "aclaracion" else None
    if r.tipo == "analisis":
        st.session_state.ultima = r          # caso actual para los seguimientos
    elif r.tipo == "sin_respaldo":
        st.session_state.ultima = None       # caso nuevo sin análisis citable
    # Si aún no se habló de ningún caso, se vuelven a ofrecer las opciones
    if r.tipo in ("charla", "fuera_alcance") and st.session_state.ultima is None:
        st.session_state.menu = True


def historial_previo() -> list[dict]:
    # Solo texto, sin el saludo ni el último mensaje del usuario
    return [{"role": m["role"], "content": texto_mensaje(m)}
            for m in st.session_state.mensajes[1:-1]]


def error_modelo(e: Exception) -> None:
    """Avisa del error con un mensaje comprensible. El detalle técnico va solo
    al registro del servidor: nunca se muestran trazas, rutas ni claves."""
    # Se compara por nombre: al recargar el código en desarrollo, Streamlit
    # crea clases nuevas y un isinstance() con las viejas fallaría.
    clases = {c.__name__ for c in type(e).__mro__}
    if CuotaAgotada.__name__ in clases:
        clave = "error_cuota"
    elif ErrorModelo.__name__ in clases:
        log.warning("fallo del modelo: %s", e)
        clave = "error_modelo"
    else:
        log.exception("error inesperado al responder")
        clave = "error_inesperado"
    st.session_state.mensajes.append({"role": "assistant", "i18n": [clave]})


def responder(texto_usuario: str, generar) -> None:
    """Muestra el mensaje del usuario al instante y la respuesta mientras se
    escribe. `generar(al_escribir)` devuelve la Respuesta final."""
    st.session_state.mensajes.append({"role": "user", "content": texto_usuario})
    with st.chat_message("user", avatar=AVATAR["user"]):
        st.markdown(texto_usuario)
    with st.chat_message("assistant", avatar=AVATAR["assistant"]):
        marcador = st.empty()
        marcador.markdown(f'<span class="eth-pensando">{t("pensando", L)}</span>',
                          unsafe_allow_html=True)
        try:
            r = generar(lambda txt: marcador.markdown(txt + " ▌"))
            guardar_respuesta(r)
        except Exception as e:  # noqa: BLE001 - cualquier fallo se muestra sin trazas
            error_modelo(e)
    st.rerun()


if consulta:
    st.session_state.update(menu=False, ejemplos=None)
    caso_actual = st.session_state.ultima.caso if st.session_state.ultima else None
    responder(consulta, lambda escribir: asistente.procesar(
        consulta, historial_previo(), st.session_state.caso_pendiente, idioma=L,
        caso_actual=caso_actual, al_escribir=escribir))

if st.session_state.perspectiva:
    clave = st.session_state.perspectiva
    st.session_state.perspectiva = None
    nombre = prompts.perspectivas(L)[clave][0]
    responder(t("analizar_desde", L, n=nombre), lambda escribir: asistente.profundizar(
        clave, st.session_state.ultima, historial_previo(), idioma=L, al_escribir=escribir))
