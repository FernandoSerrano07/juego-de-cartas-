"""Convierte los bocetos (fondo blanco) en sprites PNG con fondo transparente.

Solo borra el blanco que toca el borde de la imagen (relleno desde las orillas),
así no se borran partes blancas del personaje: el short del Cipitío, el bigote
de Don Lencho, etc.

Uso:  python tools/preparar_sprites.py
Lee:  assets/images/<personaje>.jpg
Crea: assets/sprites/<personaje>.png
"""
from collections import deque
from pathlib import Path

from PIL import Image, ImageFilter

RAIZ = Path(__file__).resolve().parent.parent
ENTRADA = RAIZ / "assets" / "images"
SALIDA = RAIZ / "assets" / "sprites"
ALTO_FINAL = 320          # px; el juego los escala a lo que necesite
TOLERANCIA = 38           # qué tan lejos del blanco puro cuenta como fondo


def es_fondo(px):
    r, g, b = px[:3]
    return (255 - r) + (255 - g) + (255 - b) <= TOLERANCIA * 3 and max(r, g, b) - min(r, g, b) < 25


def quitar_fondo(img):
    img = img.convert("RGBA")
    w, h = img.size
    px = img.load()
    visto = bytearray(w * h)
    cola = deque()
    for x in range(w):
        cola.append((x, 0)); cola.append((x, h - 1))
    for y in range(h):
        cola.append((0, y)); cola.append((w - 1, y))

    while cola:
        x, y = cola.popleft()
        i = y * w + x
        if visto[i]:
            continue
        visto[i] = 1
        if not es_fondo(px[x, y]):
            continue
        px[x, y] = (255, 255, 255, 0)
        if x > 0: cola.append((x - 1, y))
        if x < w - 1: cola.append((x + 1, y))
        if y > 0: cola.append((x, y - 1))
        if y < h - 1: cola.append((x, y + 1))

    # Quitar la sombra gris del suelo que trae el boceto (solo en la franja de abajo,
    # para no tocar el humo gris del Cadejo)
    limite = int(h * 0.62)
    cola = deque()
    for y in range(limite, h):
        for x in range(w):
            if px[x, y][3] == 0:
                cola.append((x, y))
    visto = bytearray(w * h)
    while cola:
        x, y = cola.popleft()
        i = y * w + x
        if visto[i]:
            continue
        visto[i] = 1
        r, g, bb, al = px[x, y]
        if al != 0:
            if max(r, g, bb) - min(r, g, bb) > 30 or (r + g + bb) / 3 < 110:
                continue
            px[x, y] = (255, 255, 255, 0)
        for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if 0 <= nx < w and limite <= ny < h:
                cola.append((nx, ny))

    # Suavizar el borde: los píxeles claros pegados al fondo quedan semitransparentes
    alfa = img.getchannel("A")
    borde = alfa.filter(ImageFilter.MinFilter(3))
    a = alfa.load(); b = borde.load()
    for y in range(h):
        for x in range(w):
            if a[x, y] and not b[x, y]:
                r, g, bb, _ = px[x, y]
                claridad = (r + g + bb) / 3
                if claridad > 200:
                    px[x, y] = (r, g, bb, int(255 * (255 - claridad) / 55))
    return img


def main():
    SALIDA.mkdir(parents=True, exist_ok=True)
    for ruta in sorted(ENTRADA.glob("*.jpg")):
        img = quitar_fondo(Image.open(ruta))
        caja = img.getchannel("A").getbbox()
        img = img.crop(caja)
        escala = ALTO_FINAL / img.height
        img = img.resize((round(img.width * escala), ALTO_FINAL), Image.LANCZOS)
        destino = SALIDA / f"{ruta.stem}.png"
        img.save(destino, optimize=True)
        print(f"{ruta.stem}: {img.size[0]}x{img.size[1]} -> {destino.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
