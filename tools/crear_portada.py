"""Crea la imagen de portada que se ve mientras carga la versión web.

Uso:  python tools/crear_portada.py
Crea: assets/web/portada.jpg (1600x900) y la mete dentro de default.tmpl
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


def main():
    # Fondo: la Plaza Gerardo Barrios, oscurecida para que resalte lo de enfrente
    fondo = Image.open(RAIZ / "assets" / "images" / "escenario_san_salvador.jpg").convert("RGB")
    escala = ANCHO / fondo.width
    fondo = fondo.resize((ANCHO, round(fondo.height * escala)), Image.LANCZOS)
    desde = round(60 * escala)
    fondo = fondo.crop((0, desde, ANCHO, desde + ALTO))
    fondo = fondo.filter(ImageFilter.GaussianBlur(2))
    fondo = ImageEnhance.Brightness(fondo).enhance(0.55)
    lienzo = fondo.convert("RGBA")

    # Degradado oscuro arriba y abajo
    sombra = Image.new("RGBA", (ANCHO, ALTO))
    d = ImageDraw.Draw(sombra)
    for y in range(ALTO):
        k = max(0.0, 1 - y / 260) * 170 + max(0.0, (y - 560) / 340) * 200
        d.line([(0, y), (ANCHO, y)], fill=(16, 10, 6, int(min(230, k))))
    lienzo.alpha_composite(sombra)

    # Personajes
    filas = [("cipitio", 330, 300), ("siguanaba", 400, 640), ("cadejo", 420, 960), ("lencho", 380, 1300)]
    base_y = 860
    for nombre, alto, cx in filas:
        img = personaje(nombre, alto)
        piso = Image.new("RGBA", (int(img.width * 0.9), 50))
        ImageDraw.Draw(piso).ellipse((0, 0, piso.width, 50), fill=(0, 0, 0, 120))
        piso = piso.filter(ImageFilter.GaussianBlur(6))
        lienzo.alpha_composite(piso, (cx - piso.width // 2, base_y - 28))
        lienzo.alpha_composite(img, (cx - img.width // 2, base_y - img.height))

    # Título
    d = ImageDraw.Draw(lienzo)
    texto(d, (ANCHO // 2, 150), "JUEGO DE CARTAS", 130, (246, 196, 72), grosor=9)
    texto(d, (ANCHO // 2, 245), "Leyendas y personajes de El Salvador", 46, (250, 245, 235), grosor=5)

    destino = RAIZ / "assets" / "web" / "portada.jpg"
    destino.parent.mkdir(parents=True, exist_ok=True)
    lienzo.convert("RGB").save(destino, quality=80, optimize=True, progressive=True)
    print("portada:", destino.relative_to(RAIZ), f"({destino.stat().st_size // 1024} KB)")

    # Meterla dentro de la plantilla web, para no depender de archivos sueltos
    plantilla = RAIZ / "default.tmpl"
    if plantilla.exists():
        datos = base64.b64encode(destino.read_bytes()).decode()
        html = plantilla.read_text(encoding="utf-8")
        html = re.sub(r"url\(data:image/jpeg;base64,[^)]*\)", f"url(data:image/jpeg;base64,{datos})", html)
        plantilla.write_text(html, encoding="utf-8")
        print("portada metida en default.tmpl")


if __name__ == "__main__":
    main()
