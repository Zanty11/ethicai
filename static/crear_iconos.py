"""Genera los íconos de la app instalable (static/icono-*.png y
apple-touch-icon.png).

Dibujan el candil de static/candil-noche.svg (la llama con lentes dentro de
un candil de bronce) sobre el granate del modo oscuro, con su resplandor:
así destaca en la pantalla de inicio del celular. Uso:
python static/crear_iconos.py
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

CARPETA = Path(__file__).resolve().parent
FONDO, BRONCE, BRONCE_CLARO = "#1A0C0A", "#B98552", "#D9A464"
VIDRIO, VIDRIO_LUZ, LUZ = "#FFDF8A", "#FFF3C4", "#FFC94D"
LLAMA, LLAMA_LUZ, CARA, TINTA = "#EA6A1F", "#FFC94D", "#FFE7A8", "#3B1A12"

# Trazos de candil.svg (coordenadas de su viewBox de 120 x 120): un punto
# inicial y curvas cúbicas (c1, c2, fin)
LLAMA_FUERA = [(60, 45), ((65.5, 55), (79, 62.5), (78, 77)), ((77.5, 86), (70, 90.5), (60, 90.5)),
               ((50, 90.5), (42.5, 86), (42, 77)), ((41.3, 67), (49, 61.5), (52.5, 53.5)),
               ((55, 59), (58, 57), (60, 45))]
LLAMA_DENTRO = [(60, 58.5), ((64.8, 65.5), (71.2, 70.5), (70.6, 79)), ((70.2, 85), (65.6, 88), (60, 88)),
                ((54.4, 88), (49.8, 85), (49.4, 79)), ((48.9, 72), (55.3, 66.5), (60, 58.5))]
# Sonrisa (la curva cuadrática del SVG, escrita como cúbica)
SONRISA = [(57.2, 84), ((59.07, 85.6), (60.93, 85.6), (62.8, 84))]


def puntos(trazo, p, pasos=32):
    """Muestrea las curvas de un trazo y las lleva a píxeles con p()."""
    x0, y0 = trazo[0]
    salida = [p(x0, y0)]
    for c1, c2, fin in trazo[1:]:
        for i in range(1, pasos + 1):
            t = i / pasos
            u = 1 - t
            x = u**3 * x0 + 3 * u * u * t * c1[0] + 3 * u * t * t * c2[0] + t**3 * fin[0]
            y = u**3 * y0 + 3 * u * u * t * c1[1] + 3 * u * t * t * c2[1] + t**3 * fin[1]
            salida.append(p(x, y))
        x0, y0 = fin
    return salida


def mezcla(a: str, b: str, t: float) -> str:
    """Color entre a y b (t = 0 da a, t = 1 da b)."""
    ca = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    cb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02X}" for x, y in zip(ca, cb))


def icono(lado: int) -> Image.Image:
    sobre = 4  # se dibuja grande y se reduce, para bordes suaves
    n = lado * sobre
    # El candil (x 29-91, y 3-106) ocupa el 66 % central: cabe en la zona
    # segura de los íconos "maskable" de Android
    k = n * .66 / 103
    dx, dy = n / 2 - 60 * k, n / 2 - 55 * k
    p = lambda x, y: (dx + x * k, dy + y * k)  # noqa: E731
    caja = lambda x0, y0, x1, y1: [*p(x0, y0), *p(x1, y1)]  # noqa: E731

    img = Image.new("RGBA", (n, n), FONDO)

    # Resplandor del candil sobre el granate
    halo = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    ImageDraw.Draw(halo).ellipse(caja(14, 22, 106, 118), fill=(242, 169, 59, 120))
    img.alpha_composite(halo.filter(ImageFilter.GaussianBlur(n * .09)))

    d = ImageDraw.Draw(img)
    g = lambda w: max(1, round(w * k))  # noqa: E731  grosor de línea

    # Argolla y techo
    d.line([p(57, 3.5), p(63, 3.5)], fill=BRONCE, width=g(2.4))
    d.ellipse(caja(54.8, 4.3, 65.2, 14.7), outline=BRONCE, width=g(2.4))
    d.polygon([p(60, 15), p(85, 30), p(35, 30)], fill=BRONCE_CLARO)
    d.polygon([p(60, 15), p(85, 30), p(60, 30)], fill=mezcla(BRONCE_CLARO, BRONCE, .45))
    d.rounded_rectangle(caja(31, 28.5, 89, 36.5), radius=2.5 * k, fill=BRONCE)

    # Vidrio con luz más clara en el centro (recortada a su forma)
    d.rounded_rectangle(caja(37, 36, 83, 94), radius=8 * k, fill=VIDRIO)
    luz = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    ImageDraw.Draw(luz).ellipse(caja(42, 50, 78, 96), fill=VIDRIO_LUZ)
    luz = luz.filter(ImageFilter.GaussianBlur(n * .03))
    forma = Image.new("L", (n, n), 0)
    ImageDraw.Draw(forma).rounded_rectangle(caja(37, 36, 83, 94), radius=8 * k, fill=255)
    luz.putalpha(Image.composite(luz.getchannel("A"), forma, forma))
    img.alpha_composite(luz)
    d = ImageDraw.Draw(img)

    # La llama con lentes
    d.polygon(puntos(LLAMA_FUERA, p), fill=LLAMA)
    d.polygon(puntos(LLAMA_DENTRO, p), fill=LLAMA_LUZ)
    d.ellipse(caja(51, 72, 69, 87), fill=CARA)
    for cx in (54, 66):
        d.ellipse(caja(cx - 4.6, 72.9, cx + 4.6, 82.1), outline=TINTA, width=g(1.7))
        d.ellipse(caja(cx - 1.6, 76.4, cx + 1.6, 79.6), fill=TINTA)
    d.line([p(58.6, 77), p(61.4, 77)], fill=TINTA, width=g(1.7))
    d.line(puntos(SONRISA, p), fill=TINTA, width=g(1.6), joint="curve")

    # Borde del vidrio, brillo y base
    d.rounded_rectangle(caja(37, 36, 83, 94), radius=8 * k, outline=BRONCE, width=g(3))
    d.line([p(42.5, 44), p(42.5, 58)], fill=mezcla(VIDRIO, "#FFFFFF", .55), width=g(2.4))
    d.rounded_rectangle(caja(29, 92, 91, 102), radius=3 * k, fill=BRONCE)
    d.rounded_rectangle(caja(36, 101, 84, 106), radius=2 * k, fill=BRONCE_CLARO)

    return img.convert("RGB").resize((lado, lado), Image.LANCZOS)


if __name__ == "__main__":
    for lado in (192, 512, 180):
        nombre = "apple-touch-icon.png" if lado == 180 else f"icono-{lado}.png"
        icono(lado).save(CARPETA / nombre, optimize=True)
        print(nombre)
