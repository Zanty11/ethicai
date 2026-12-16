"""Genera los íconos de la app instalable (static/icono-*.png).

Uso: python static/crear_iconos.py
"""
from pathlib import Path

from PIL import Image, ImageDraw

CARPETA = Path(__file__).resolve().parent


def icono(lado: int) -> Image.Image:
    escala = 4  # se dibuja grande y se reduce, para bordes suaves
    n = lado * escala
    img = Image.new("RGB", (n, n))
    d = ImageDraw.Draw(img)
    # Degradado diagonal, el mismo del logo de la app (#1E3A8A -> #3B5BDB -> #7C3AED)
    paradas = [(0, (30, 58, 138)), (.6, (59, 91, 219)), (1, (124, 58, 237))]
    for i in range(2 * n):
        x = i / (2 * n)
        for (a, ca), (b, cb) in zip(paradas, paradas[1:]):
            if a <= x <= b:
                k = (x - a) / (b - a)
                color = tuple(round(ca[j] + (cb[j] - ca[j]) * k) for j in range(3))
        d.line([(i, 0), (0, i)], fill=color, width=2)
    # Balanza blanca
    blanco, g = (255, 255, 255), n // 40
    cx = n / 2
    d.rounded_rectangle([cx - g, n * .26, cx + g, n * .72], radius=g, fill=blanco)      # poste
    d.rounded_rectangle([n * .30, n * .70, n * .70, n * .70 + 2.4 * g], radius=g, fill=blanco)  # base
    d.rounded_rectangle([n * .22, n * .30, n * .78, n * .30 + 2 * g], radius=g, fill=blanco)    # brazo
    d.ellipse([cx - 2.2 * g, n * .22, cx + 2.2 * g, n * .22 + 4.4 * g], fill=blanco)
    for px in (n * .27, n * .73):                                                        # platillos
        d.line([(px, n * .31), (px - n * .10, n * .52)], fill=blanco, width=g)
        d.line([(px, n * .31), (px + n * .10, n * .52)], fill=blanco, width=g)
        d.chord([px - n * .13, n * .44, px + n * .13, n * .60], 0, 180, fill=blanco)
    return img.resize((lado, lado), Image.LANCZOS)


if __name__ == "__main__":
    for lado in (192, 512, 180):
        nombre = "apple-touch-icon.png" if lado == 180 else f"icono-{lado}.png"
        icono(lado).save(CARPETA / nombre, optimize=True)
        print(nombre)
