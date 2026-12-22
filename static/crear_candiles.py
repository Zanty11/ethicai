"""Genera los SVG del candil de EthicAI en static/ (portada, avatar y
mientras piensa), cada uno en versión de día y de noche (-noche, de bronce
claro para que se vea sobre el granate). Uso: python static/crear_candiles.py
"""

from pathlib import Path

DESTINO = Path(__file__).resolve().parent
METAL, METAL_CLARO, TINTA = "#5A3A22", "#7A5233", "#3B1A12"
NOCHE = {"#5A3A22": "#B98552", "#7A5233": "#D9A464"}  # bronce que se ve sobre el granate

APAGADO = ('<radialGradient id="vidrio-apagado" cx=".5" cy=".75" r=".75"><stop offset="0" stop-color="#F3E6CC"/>'
           '<stop offset=".7" stop-color="#DCCBAA"/><stop offset="1" stop-color="#C9B590"/></radialGradient>')

DEFS = """<defs>
<radialGradient id="halo"><stop offset="0" stop-color="#FFC94D" stop-opacity=".55"/><stop offset=".45" stop-color="#F2A93B" stop-opacity=".22"/><stop offset="1" stop-color="#F2A93B" stop-opacity="0"/></radialGradient>
<radialGradient id="vidrio" cx=".5" cy=".7" r=".7"><stop offset="0" stop-color="#FFF3C4"/><stop offset=".6" stop-color="#FFDF8A"/><stop offset="1" stop-color="#F7C25C"/></radialGradient>
</defs>"""

def cuerpo(vidrio="vidrio", vidrio_opacidad=".95"):
    return f"""<path d="M57 3.5h6" stroke="{METAL}" stroke-width="2.4" stroke-linecap="round"/>
<circle cx="60" cy="9.5" r="5.2" fill="none" stroke="{METAL}" stroke-width="2.4"/>
<path d="M60 15L85 30H35Z" fill="{METAL_CLARO}"/><path d="M60 15L85 30H60Z" fill="{METAL}" opacity=".45"/>
<rect x="31" y="28.5" width="58" height="8" rx="2.5" fill="{METAL}"/>
<rect x="37" y="36" width="46" height="58" rx="8" fill="url(#{vidrio})" opacity="{vidrio_opacidad}" stroke="{METAL}" stroke-width="3"/>"""

def delante():
    return f"""<path d="M42.5 44v14" stroke="#FFFFFF" stroke-width="2.4" stroke-linecap="round" opacity=".55"/>
<rect x="29" y="92" width="62" height="10" rx="3" fill="{METAL}"/>
<rect x="36" y="101" width="48" height="5" rx="2" fill="{METAL_CLARO}"/>"""

SONRISA = "M57.2 84Q60 86.4 62.8 84"
DUDA = "M57.6 84.8Q60 83.8 62.4 84.8"  # boca de duda, casi recta


def llama(mirar=0.0, clase="llama", boca=SONRISA, alto=0):
    return f"""<g class="{clase}"><path d="M60 45C65.5 55 79 62.5 78 77C77.5 86 70 90.5 60 90.5C50 90.5 42.5 86 42 77C41.3 67 49 61.5 52.5 53.5C55 59 58 57 60 45Z" fill="#EA6A1F"/>
<path d="M60 58.5C64.8 65.5 71.2 70.5 70.6 79C70.2 85 65.6 88 60 88C54.4 88 49.8 85 49.4 79C48.9 72 55.3 66.5 60 58.5Z" fill="#FFC94D"/>
<ellipse cx="60" cy="79.5" rx="9" ry="7.5" fill="#FFE7A8"/>
<g fill="#FFF8E6" fill-opacity=".35" stroke="{TINTA}" stroke-width="1.7"><circle cx="54" cy="77.5" r="4.6"/><circle cx="66" cy="77.5" r="4.6"/></g>
<path d="M58.6 77h2.8" stroke="{TINTA}" stroke-width="1.7"/>
<g class="ojos" fill="{TINTA}"><circle cx="{54 + mirar}" cy="{78 - alto}" r="1.6"/><circle cx="{66 + mirar}" cy="{78 - alto}" r="1.6"/></g>
<path d="{boca}" fill="none" stroke="{TINTA}" stroke-width="1.6" stroke-linecap="round"/></g>"""

def svg(etiqueta, estilo, halo, centro, extra="", vidrio="vidrio"):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120" role="img" aria-label="{etiqueta}">
<style>.llama,.ojos,.halo,.chispa{{transform-box:view-box}}{estilo}
@media (prefers-reduced-motion:reduce){{.llama,.ojos,.halo,.chispa{{animation:none}}}}</style>
{DEFS.replace("</defs>", APAGADO + "</defs>") if vidrio == "vidrio-apagado" else DEFS}
{halo}{cuerpo(vidrio)}
{centro}
{delante()}{extra}
</svg>
"""

ARDE = """.llama{transform-origin:60px 90px;animation:arde 2.6s ease-in-out infinite}
.ojos{transform-origin:60px 78px;animation:parpadeo 5s infinite}
.halo{transform-origin:60px 66px;animation:respira 4s ease-in-out infinite alternate}
@keyframes arde{0%,100%{transform:none}30%{transform:scale(1.02,1.05) skewX(-2deg)}65%{transform:scale(.99,1.02) skewX(1.5deg)}}
@keyframes parpadeo{0%,92%,100%{transform:none}95%{transform:scaleY(.1)}}
@keyframes respira{from{opacity:.75;transform:scale(.96)}to{opacity:1;transform:scale(1.04)}}"""

HALO = '<circle class="halo" cx="60" cy="66" r="58" fill="url(#halo)"/>'
CHISPAS = """<g fill="#FFC94D"><circle class="chispa c1" cx="52" cy="40" r="1.6"/><circle class="chispa c2" cx="66" cy="42" r="1.3"/><circle class="chispa c3" cx="58" cy="38" r="1.1"/></g>"""
SUBEN = """.chispa{animation:sube 2.4s ease-out infinite;opacity:0}.c2{animation-delay:.8s}.c3{animation-delay:1.6s}
@keyframes sube{0%{opacity:0;transform:translate(0,0)}20%{opacity:1}100%{opacity:0;transform:translate(2px,-30px)}}"""

archivos = {
    # Portada y logo: arde tranquilo y el halo respira
    "candil.svg": svg("Candil de EthicAI: una llama con lentes", ARDE, HALO, llama()),
    # Mientras piensa: la llama parpadea más rápido y suben chispas
    "candil-piensa.svg": svg("EthicAI está pensando",
        ARDE.replace("2.6s", "0.9s").replace("4s ease", "1.2s ease") + SUBEN, HALO, llama(), CHISPAS),
    # Respuesta lista: quieto, con más luz (avatar del chat; sin animación para no distraer)
    "candil-avatar.svg": svg("EthicAI", ".ojos{transform-origin:60px 78px;animation:parpadeo 6s infinite}"
        "@keyframes parpadeo{0%,94%,100%{transform:none}97%{transform:scaleY(.1)}}",
        HALO, llama()),
}
# Falta contexto: el candil sin luz. La llama queda chica y tenue, mira de
# reojo hacia arriba con cara de duda y sube un hilo de humo
APAGADA = llama(mirar=-1.3, alto=1, boca=DUDA).replace(
    '<g class="llama">', '<g class="llama" opacity=".8" transform="translate(60 90) scale(.78) translate(-60 -90)">', 1)
HUMO = (f'<path class="humo" d="M60 53c-3-3.5 3-6 0-9.5s3-6 0-9" fill="none" stroke="#9A8C7A" '
        'stroke-width="1.6" stroke-linecap="round" opacity=".55"/>')
archivos["candil-apagado.svg"] = svg(
    "EthicAI necesita más contexto",
    ".ojos{transform-origin:60px 78px;animation:parpadeo 6s infinite}"
    ".humo{transform-box:view-box;animation:humo 3.5s ease-in-out infinite}"
    "@keyframes parpadeo{0%,94%,100%{transform:none}97%{transform:scaleY(.1)}}"
    "@keyframes humo{0%,100%{opacity:.25;transform:none}50%{opacity:.6;transform:translateY(-2px)}}"
    "@media (prefers-reduced-motion:reduce){.humo{animation:none}}",
    "", APAGADA, HUMO, vidrio="vidrio-apagado")

# Ícono de la pestaña: sin halo, recortado al candil para que se lea a 16 px
# y de bronce claro, que se ve sobre pestañas claras y oscuras
icono = svg("EthicAI", "", "", llama()).replace('viewBox="0 0 120 120"', 'viewBox="27 2 66 106"')
for oscuro, claro in NOCHE.items():
    icono = icono.replace(oscuro, claro)
archivos["candil-icono.svg"] = icono

for nombre, texto in archivos.items():
    (DESTINO / nombre).write_text(texto, encoding="utf-8")
    if "icono" in nombre:  # la pestaña es igual de día y de noche
        continue
    for a, b in NOCHE.items():
        texto = texto.replace(a, b)
    (DESTINO / nombre.replace(".svg", "-noche.svg")).write_text(texto, encoding="utf-8")
    print(nombre, len(texto))
