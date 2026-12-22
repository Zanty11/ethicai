"""Genera los íconos de la app instalable (static/icono-*.png).

Dibujan la mascota anterior (la llama con gafas, antes en static/mascota.svg) sobre el papel
de la app. Uso: python static/crear_iconos.py
"""
from pathlib import Path

from PIL import Image, ImageDraw

CARPETA = Path(__file__).resolve().parent
PAPEL, BURDEOS, AMBAR, CREMA, TINTA = "#FBF8F3", "#9F1239", "#F2B45A", "#FCE7B8", "#3B1A12"

# Trazos de mascota.svg (coordenadas de su viewBox de 120 x 120): un punto
# inicial y curvas cúbicas (c1, c2, fin); una "L" es una recta
CUERPO = [(88, 8), ((90, 26), (84, 36), (82, 44)), ((92, 58), (90, 80), (74, 90)),
          ((66, 96), (54, 96), (46, 90)), ((30, 80), (28, 58), (38, 44)),
          ((46, 32), (52, 26), (58, 10)), ((66, 22), (80, 22), (88, 8))]
BRAZO = [(84, 68), ((92, 64), (95, 56), (93, 49)), ((98, 56), (97, 68), (87, 75))]
BRAZO_IZQ = [(38, 72), ((30, 68), (27, 60), (29, 53)), ((24, 60), (25, 72), (35, 79))]
BRAZO_IZQ_LUZ = [(37, 73), ((32, 70), (30, 65), (30, 60)), ((28, 65), (30, 71), (35, 76))]
BRAZO_LUZ = [(85, 69), ((90, 66), (92, 61), (92, 56)), ((94, 61), (92, 67), (87, 72))]
INTERIOR = [(60, 32), ((67, 39), (76, 39), (81, 31)), ((83, 43), (79, 50), (76, 54)),
            ((84, 64), (82, 79), (70, 85)), ((64, 88), (56, 88), (50, 85)),
            ((38, 78), (38, 62), (46, 52)), ((52, 44), (56, 40), (60, 32))]


def puntos(trazo, escala, dx, dy, pasos=24):
    """Muestrea las curvas de un trazo y las lleva a píxeles."""
    x0, y0 = trazo[0]
    salida = [(x0, y0)]
    for c1, c2, fin in trazo[1:]:
        for i in range(1, pasos + 1):
            t = i / pasos
            u = 1 - t
            x = u**3 * x0 + 3 * u * u * t * c1[0] + 3 * u * t * t * c2[0] + t**3 * fin[0]
            y = u**3 * y0 + 3 * u * u * t * c1[1] + 3 * u * t * t * c2[1] + t**3 * fin[1]
            salida.append((x, y))
        x0, y0 = fin
    return [(dx + x * escala, dy + y * escala) for x, y in salida]


def icono(lado: int) -> Image.Image:
    sobre = 4  # se dibuja grande y se reduce, para bordes suaves
    n = lado * sobre
    img = Image.new("RGB", (n, n), PAPEL)
    d = ImageDraw.Draw(img)
    # La figura (x 24-98, y 8-110) ocupa el 66 % central: cabe en la zona
    # segura de los íconos "maskable" de Android
    k = n * .66 / 102
    dx, dy = n / 2 - 63 * k, n / 2 - 59 * k
    p = lambda x, y: (dx + x * k, dy + y * k)  # noqa: E731

    for x in (54, 68):  # piernas
        d.line([p(x, 92), p(x, 107)], fill=BURDEOS, width=round(6 * k))
        d.ellipse([*p(x - 3, 104), *p(x + 3, 110)], fill=BURDEOS)
    for trazo, color in ((BRAZO_IZQ, BURDEOS), (BRAZO_IZQ_LUZ, AMBAR), (CUERPO, BURDEOS), (BRAZO, BURDEOS), (BRAZO_LUZ, AMBAR),
                         (INTERIOR, AMBAR)):
        d.polygon(puntos(trazo, k, dx, dy), fill=color)
    d.ellipse([*p(47, 51), *p(77, 77)], fill=CREMA)
    g = max(1, round(2 * k))
    for cx in (55.5, 69.5):  # gafas y ojos
        d.ellipse([*p(cx - 6, 56), *p(cx + 6, 68)], outline=TINTA, width=g)
        d.ellipse([*p(cx - 2.3, 60.7), *p(cx + 2.3, 65.3)], fill=TINTA)
    d.line([p(61.5, 61.5), p(63.5, 61.5)], fill=TINTA, width=g)
    d.line([p(49.5, 60.5), p(46, 58.5)], fill=TINTA, width=g)
    d.arc([*p(59.5, 69.5), *p(65.5, 74.5)], 20, 160, fill=TINTA, width=g)  # sonrisa
    return img.resize((lado, lado), Image.LANCZOS)


if __name__ == "__main__":
    for lado in (192, 512, 180):
        nombre = "apple-touch-icon.png" if lado == 180 else f"icono-{lado}.png"
        icono(lado).save(CARPETA / nombre, optimize=True)
        print(nombre)
