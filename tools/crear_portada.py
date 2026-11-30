"""Crea la imagen de portada que se ve mientras carga la versión web.

Uso:  python tools/crear_portada.py
Crea: assets/web/portada.jpg (1600x900, compu) y portada_vertical.jpg (900x1600, teléfono)
      y arma default.tmpl a partir de tools/plantilla_web.tmpl con las dos adentro
"""
import base64
import io
import os
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "tools"))
from preparar_sprites import quitar_fondo  # noqa: E402

ANCHO, ALTO = 1600, 900


def fuente(tam):
    import pygame
    ruta = os.path.join(os.path.dirname(pygame.__file__), "freesansbold.ttf")
    return ImageFont.truetype(ruta, tam)


def texto(draw, xy, cadena, tam, relleno, borde=(25, 16, 10), grosor=6):
    f = fuente(tam)
    draw.text(xy, cadena, font=f, fill=relleno, anchor="mm", stroke_width=grosor, stroke_fill=borde)


def personaje(nombre, alto):
    img = quitar_fondo(Image.open(RAIZ / "assets" / "images" / f"{nombre}.jpg"))
    img = img.crop(img.getchannel("A").getbbox())
    return img.resize((round(img.width * alto / img.height), alto), Image.LANCZOS)


def fondo_plaza(ancho, alto, centro_x=0.5):
    """La Plaza Gerardo Barrios, oscurecida para que resalte lo de enfrente."""
    fondo = Image.open(RAIZ / "assets" / "images" / "escenario_san_salvador.jpg").convert("RGB")
    escala = max(ancho / fondo.width, alto / fondo.height)
    fondo = fondo.resize((round(fondo.width * escala), round(fondo.height * escala)), Image.LANCZOS)
    x0 = round((fondo.width - ancho) * centro_x)
    y0 = min(round(60 * escala), fondo.height - alto)
    fondo = fondo.crop((x0, y0, x0 + ancho, y0 + alto)).filter(ImageFilter.GaussianBlur(2))
    lienzo = ImageEnhance.Brightness(fondo).enhance(0.55).convert("RGBA")
    sombra = Image.new("RGBA", (ancho, alto))
    d = ImageDraw.Draw(sombra)
    for y in range(alto):
        k = max(0.0, 1 - y / (alto * 0.29)) * 170 + max(0.0, (y - alto * 0.62) / (alto * 0.38)) * 200
        d.line([(0, y), (ancho, y)], fill=(16, 10, 6, int(min(230, k))))
    lienzo.alpha_composite(sombra)
    return lienzo


def poner_personajes(lienzo, filas, base_y):
    for nombre, alto, cx in filas:
        img = personaje(nombre, alto)
        piso = Image.new("RGBA", (int(img.width * 0.9), 50))
        ImageDraw.Draw(piso).ellipse((0, 0, piso.width, 50), fill=(0, 0, 0, 120))
        piso = piso.filter(ImageFilter.GaussianBlur(6))
        lienzo.alpha_composite(piso, (cx - piso.width // 2, base_y - 28))
        lienzo.alpha_composite(img, (cx - img.width // 2, base_y - img.height))


def guardar(lienzo, nombre):
    destino = RAIZ / "assets" / "web" / nombre
    destino.parent.mkdir(parents=True, exist_ok=True)
    lienzo.convert("RGB").save(destino, quality=78, optimize=True, progressive=True)
    print("portada:", destino.relative_to(RAIZ), f"({destino.stat().st_size // 1024} KB)")
    return destino


def main():
    # Horizontal (compu)
    h = fondo_plaza(ANCHO, ALTO)
    poner_personajes(h, [("cipitio", 330, 300), ("siguanaba", 400, 640), ("cadejo", 420, 960), ("lencho", 380, 1300)], 860)
    d = ImageDraw.Draw(h)
    texto(d, (ANCHO // 2, 150), "JUEGO DE CARTAS", 130, (246, 196, 72), grosor=9)
    texto(d, (ANCHO // 2, 245), "Leyendas y personajes de El Salvador", 46, (250, 245, 235), grosor=5)
    horizontal = guardar(h, "portada.jpg")

    # Vertical (teléfono)
    va, vh = 900, 1600
    v = fondo_plaza(va, vh)
    poner_personajes(v, [("siguanaba", 430, 250), ("cadejo", 450, 650)], 1080)
    poner_personajes(v, [("cipitio", 360, 250), ("lencho", 410, 650)], 1480)
    d = ImageDraw.Draw(v)
    texto(d, (va // 2, 200), "JUEGO DE", 150, (246, 196, 72), grosor=10)
    texto(d, (va // 2, 350), "CARTAS", 170, (246, 196, 72), grosor=10)
    texto(d, (va // 2, 470), "Leyendas y personajes", 54, (250, 245, 235), grosor=5)
    texto(d, (va // 2, 535), "de El Salvador", 54, (250, 245, 235), grosor=5)
    vertical = guardar(v, "portada_vertical.jpg")

    # Armar la página de carga (default.tmpl) con las dos portadas adentro
    plantilla = (RAIZ / "tools" / "plantilla_web.tmpl").read_text(encoding="utf-8")
    plantilla = plantilla.replace("PORTADA_H", base64.b64encode(horizontal.read_bytes()).decode())
    plantilla = plantilla.replace("PORTADA_V", base64.b64encode(vertical.read_bytes()).decode())
    (RAIZ / "default.tmpl").write_text(plantilla, encoding="utf-8")
    print("default.tmpl listo")


if __name__ == "__main__":
    main()
