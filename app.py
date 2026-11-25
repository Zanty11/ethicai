"""EthicAI - interfaz web en Streamlit.

Ejecutar localmente:
    streamlit run app.py

Idiomas: español, inglés y portugués. El idioma se elige en la cabecera y
se recuerda en la URL (?lang=es|en|pt), de modo que se puede compartir un
enlace directo a la versión en otro idioma.
"""

from __future__ import annotations

from datetime import datetime

import streamlit as st

from ethicai import config, historial, prompts
from ethicai.i18n import IDIOMAS, nombre_documento, normalizar, t
from ethicai.indice import Indice
from ethicai.llm import ClienteGemini, CuotaAgotada, ErrorModelo
from ethicai.orquestador import Asistente

st.set_page_config(page_title="EthicAI · UTPL", page_icon="⚖️", layout="centered")

AVATAR = {"assistant": "⚖️", "user": "🧑‍🎓"}


# ---------------------------------------------------------------------------
# Estilos
# ---------------------------------------------------------------------------

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

html, body, [class*="css"], .stMarkdown, button, input, textarea {
    font-family: 'Inter', system-ui, sans-serif;
}
#MainMenu, footer {visibility: hidden;}
.block-container {padding-top: 2rem; padding-bottom: 6rem; max-width: 820px;}

/* Cabecera */
.eth-hero {
    background: linear-gradient(135deg, #1E3A8A 0%, #3B5BDB 55%, #7C3AED 100%);
    border-radius: 18px;
    padding: 1.6rem 1.8rem 1.4rem;
    color: #fff;
    box-shadow: 0 10px 30px rgba(30, 58, 138, .25);
    margin-bottom: .6rem;
}
.eth-hero h1 {
    font-size: 2.1rem; font-weight: 700; margin: 0; padding: 0;
    color: #fff; letter-spacing: -.02em;
}
.eth-hero p {margin: .35rem 0 0; opacity: .92; font-size: 1rem; line-height: 1.45;}
.eth-badge {
    display: inline-block; font-size: .72rem; font-weight: 600;
    letter-spacing: .06em; text-transform: uppercase;
    background: rgba(255,255,255,.18); border: 1px solid rgba(255,255,255,.3);
    border-radius: 999px; padding: .18rem .65rem; margin-bottom: .7rem;
}

/* Mensajes */
[data-testid="stChatMessage"] {
    border-radius: 14px;
    padding: .9rem 1rem;
    border: 1px solid rgba(128,128,128,.16);
    background: rgba(128,128,128,.035);
}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]),
[data-testid="stChatMessage"]:has([aria-label="Chat message from user"]) {
    background: rgba(59, 91, 219, .08);
    border-color: rgba(59, 91, 219, .22);
}
[data-testid="stChatMessage"] h4 {margin-top: 0;}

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
.st-key-menu .stButton > button {min-height: 100px; align-items: flex-start;}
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
/* Ejemplos */
.st-key-ejemplos .stButton > button {text-align: left; justify-content: flex-start; padding: .65rem 1rem;}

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
.eth-creditos {font-size: .75rem; opacity: .6; margin-top: 1rem;}

/* Botón principal (Nueva conversación) */
.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #1E3A8A, #3B5BDB);
    color: #fff; border: none;
}
.stButton > button[kind="primary"]:hover {color: #fff; filter: brightness(1.1);}

/* Historial en la barra lateral */
.st-key-historial [data-testid="stHorizontalBlock"] {gap: .1rem; margin-bottom: -.6rem;}
.st-key-historial .stButton > button {
    justify-content: flex-start; text-align: left; min-height: 0;
    padding: .32rem .55rem; font-size: .86rem; font-weight: 400;
    border-radius: 8px; transform: none !important; box-shadow: none !important;
}
.st-key-historial .stButton > button[kind="tertiary"] {border-color: transparent;}
.st-key-historial .stButton > button[kind="tertiary"]:hover {background: rgba(59, 91, 219, .08);}
.st-key-historial [data-testid="stColumn"]:first-child button,
.st-key-historial [data-testid="stColumn"]:first-child button > div,
.st-key-historial [data-testid="stColumn"]:first-child button > div > span {
    justify-content: flex-start !important; text-align: left !important;
}
.st-key-historial .stButton > button > div,
.st-key-historial .stButton > button > div > span {width: 100%; overflow: hidden;}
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
    --eth-accent: #A5B4FC;
}
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"],
[data-testid="stHeader"], [data-testid="stBottom"], [data-testid="stBottom"] > div,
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

/* Mensajes */
[data-testid="stChatMessage"] {
    background: var(--eth-surface) !important;
    border-color: var(--eth-border) !important;
}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]),
[data-testid="stChatMessage"]:has([aria-label="Chat message from user"]) {
    background: rgba(99, 102, 241, .16) !important;
    border-color: rgba(129, 140, 248, .35) !important;
}
[data-testid="stChatMessage"] [data-testid^="stChatMessageAvatar"] {
    background: rgba(148,163,184,.16) !important;
}
[data-testid="stChatMessage"] code {background: rgba(148,163,184,.15); color: var(--eth-accent);}

/* Botones y controles */
.st-key-historial .stButton > button[kind="tertiary"] {
    background: transparent !important; border-color: transparent !important;
}
.st-key-historial .stButton > button[kind="tertiary"]:hover {background: rgba(148,163,184,.12) !important;}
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
.eth-hero {box-shadow: 0 10px 30px rgba(0, 0, 0, .45);}
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Inicialización
# ---------------------------------------------------------------------------

@st.cache_resource(show_spinner=False)
def cargar_asistente() -> Asistente:
    cliente = ClienteGemini()
    indice = Indice.construir(config.CARPETA_FUENTES, config.CARPETA_INDICE, cliente)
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
    st.session_state.terminado = False
    st.session_state.conv_id = historial.nuevo_id()  # conversación actual en el historial


def texto_mensaje(m: dict) -> str:
    """Contenido visible de un mensaje en el idioma actual."""
    if "i18n" not in m:
        return m["content"]
    clave, *sub = m["i18n"]
    valor = t(clave, L)
    for s in sub:
        valor = valor[s]
    return valor


if "mensajes" not in st.session_state:
    estado_inicial()
if "conversaciones" not in st.session_state:
    st.session_state.conversaciones = {}      # id -> conversación (ver ethicai/historial.py)
    st.session_state.historial_cargado = False

try:
    with st.spinner(t("cargando", L)):
        asistente = cargar_asistente()
except ErrorModelo as e:
    st.error(t("error_clave", L, e=e))
    st.stop()
except FileNotFoundError as e:
    st.error(t("error_fuentes", L, e=e))
    st.stop()


# ---------------------------------------------------------------------------
# Cabecera
# ---------------------------------------------------------------------------

st.markdown(f"""
<div class="eth-hero">
  <span class="eth-badge">{t("insignia", L)}</span>
  <h1>⚖️ EthicAI</h1>
  <p>{t("subtitulo", L)}</p>
</div>
""", unsafe_allow_html=True)

with st.container(key="ajustes", horizontal=True, horizontal_alignment="distribute"):
    st.segmented_control(
        t("idioma", L), options=list(IDIOMAS), format_func=IDIOMAS.get,
        default=L, key="selector_idioma", on_change=cambiar_idioma,
        label_visibility="collapsed",
    )
    st.segmented_control(
        t("tema", L), options=["claro", "oscuro"], format_func=lambda k: t(k, L),
        default=st.session_state.tema, key="selector_tema", on_change=cambiar_tema,
        label_visibility="collapsed",
    )


# ---------------------------------------------------------------------------
# Barra lateral
# ---------------------------------------------------------------------------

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
export default function(component) {
    const { data, setStateValue } = component;
    const CLAVE = "ethicai.historial.v1";
    if (!data) return;
    if (data.pedir) {
        let valor = "";
        try { valor = window.localStorage.getItem(CLAVE) || ""; } catch (e) {}
        setStateValue("cargado", valor);
    }
    if (typeof data.guardar === "string") {
        try { window.localStorage.setItem(CLAVE, data.guardar); } catch (e) {}
    }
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
    if conv_id == st.session_state.conv_id:
        estado_inicial()


def borrar_historial() -> None:
    st.session_state.conversaciones = {}
    estado_inicial()


sincronizar_conversacion()

with st.sidebar:
    cargado = st.session_state.historial_cargado
    almacen = almacen_local(
        key="almacen",
        data={"pedir": not cargado,
              # No se escribe nada hasta haber leído lo guardado, para no pisarlo
              "guardar": historial.a_json(st.session_state.conversaciones) if cargado else None},
        on_cargado_change=lambda: None,
    )
    leido = getattr(almacen, "cargado", None)
    if not cargado and leido is not None:
        guardadas = historial.desde_json(leido)
        guardadas.update(st.session_state.conversaciones)  # lo de esta sesión manda
        st.session_state.conversaciones = guardadas
        st.session_state.historial_cargado = True
        st.rerun()

    st.markdown("## ⚖️ EthicAI")
    st.caption(t("subtitulo", L))
    st.button(t("nueva_conversacion", L), type="primary", use_container_width=True,
              on_click=estado_inicial)

    st.markdown(f"**{t('historial', L)}**")
    conversaciones = historial.ordenar(st.session_state.conversaciones)
    with st.container(key="historial"):
        if not conversaciones:
            st.caption(t("sin_historial", L))
        for c in conversaciones:
            actual = c["id"] == st.session_state.conv_id
            col_titulo, col_borrar = st.columns([6, 1], vertical_alignment="center", gap="small")
            col_titulo.button(
                c["titulo"], key=f"conv_{c['id']}", use_container_width=True,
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
    st.download_button(
        t("descargar", L), data=exportar_markdown(), file_name=t("nombre_archivo", L),
        mime="text/markdown", use_container_width=True,
        disabled=len(st.session_state.mensajes) < 2,
    )
    if conversaciones:
        with st.popover(t("borrar_historial", L), use_container_width=True):
            st.caption(t("confirmar_borrado", L))
            st.button(t("si_borrar", L), on_click=borrar_historial, use_container_width=True)
    st.caption(t("aviso", L))
    st.markdown(f'<div class="eth-creditos">{t("creditos", L)}</div>', unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Historial
# ---------------------------------------------------------------------------

def mostrar_fuentes(fragmentos) -> None:
    with st.expander(t("fragmentos_consultados", L)):
        for r in fragmentos:
            f = r.fragmento
            st.markdown(f"**[{f.etiqueta}]** · {t('similitud', L)} {r.similitud:.2f}")
            st.caption(f.texto)


for m in st.session_state.mensajes:
    with st.chat_message(m["role"], avatar=AVATAR[m["role"]]):
        st.markdown(texto_mensaje(m))
        if m.get("citas_eliminadas"):
            st.warning(t("citas_eliminadas", L, c=", ".join(m["citas_eliminadas"])))
        if m.get("fragmentos"):
            mostrar_fuentes(m["fragmentos"])


# ---------------------------------------------------------------------------
# Entrada del usuario
# ---------------------------------------------------------------------------
# El chat siempre está abierto: se puede escribir en cualquier momento, sin
# usar las opciones. La entrada se lee antes de dibujar los botones para no
# mostrarlos mientras se genera una respuesta.

escrito = st.chat_input(t("placeholder", L))
consulta = escrito or st.session_state.entrada
st.session_state.entrada = None
ocupado = bool(consulta or st.session_state.perspectiva)


# ---------------------------------------------------------------------------
# Botones de navegación (atajos opcionales)
# ---------------------------------------------------------------------------

def elegir_opcion(clave: str) -> None:
    st.session_state.menu = False
    st.session_state.terminado = False
    st.session_state.mensajes.append({"role": "user", "i18n": ["opciones", clave]})
    st.session_state.mensajes.append({"role": "assistant", "i18n": ["mensaje_opcion", clave]})
    st.session_state.ejemplos = clave if clave in t("ejemplos", L) else None


if not ocupado:
    if st.session_state.menu:
        with st.container(key="menu"):
            cols = st.columns(2)
            descripciones = t("opciones_desc", L)
            for i, (clave, etiqueta) in enumerate(t("opciones", L).items()):
                if cols[i % 2].button(f"{etiqueta}\n\n{descripciones[clave]}",
                                      key=f"op_{clave}", use_container_width=True):
                    elegir_opcion(clave)
                    st.rerun()

    if st.session_state.ejemplos:
        with st.container(key="ejemplos"):
            for i, ejemplo in enumerate(t("ejemplos", L)[st.session_state.ejemplos]):
                if st.button(f"💬 {ejemplo}", key=f"ej_{i}", use_container_width=True):
                    st.session_state.entrada = ejemplo
                    st.session_state.ejemplos = None
                    st.rerun()

    if st.session_state.terminado:
        st.info(t("terminada", L))
    else:
        if st.session_state.ultima is not None:
            st.caption(t("profundizar", L))
            cols = st.columns(3)
            for i, (clave, (nombre, _)) in enumerate(prompts.perspectivas(L).items()):
                if cols[i].button(nombre, key=f"pe_{clave}", use_container_width=True):
                    st.session_state.perspectiva = clave
                    st.rerun()

        if len(st.session_state.mensajes) > 2 and not st.session_state.menu:
            c1, c2 = st.columns(2)
            if c1.button(t("nueva_consulta", L), use_container_width=True):
                st.session_state.update(menu=True, ultima=None, caso_pendiente=None, ejemplos=None)
                st.session_state.mensajes.append({"role": "assistant", "i18n": ["otro_caso"]})
                st.rerun()
            if c2.button(t("terminar", L), use_container_width=True):
                st.session_state.mensajes.append({"role": "assistant", "i18n": ["despedida"]})
                st.session_state.update(terminado=True, ejemplos=None, ultima=None,
                                        caso_pendiente=None)
                st.rerun()


# ---------------------------------------------------------------------------
# Procesamiento
# ---------------------------------------------------------------------------

def guardar_respuesta(r) -> None:
    mensaje = {"role": "assistant", "content": r.texto, "tipo": r.tipo}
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
    if isinstance(e, CuotaAgotada):
        texto = t("error_cuota", L)
    else:
        texto = f"{t('error_modelo', L)}\n\n`{str(e)[:200]}`"
    st.session_state.mensajes.append({"role": "assistant", "content": texto})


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
        except ErrorModelo as e:
            error_modelo(e)
    st.rerun()


if consulta:
    st.session_state.update(menu=False, ejemplos=None, terminado=False)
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
