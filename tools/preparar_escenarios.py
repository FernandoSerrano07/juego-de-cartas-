"""Convierte las imágenes de escenarios (Leonardo) en el fondo del campo de batalla.

El campo es una franja horizontal de 1280 x 452. De cada imagen se toma una
banda horizontal empezando en la altura "desde" (en píxeles de la imagen
original) y se escala a ese tamaño. Si la imagen ya viene en 16:9, se usa más.

Uso:  python tools/preparar_escenarios.py
Lee:  assets/images/escenario_<nombre>.jpg
Crea: assets/escenarios/<nombre>.jpg
"""
from pathlib import Path

from PIL import Image, ImageEnhance

RAIZ = Path(__file__).resolve().parent.parent
ANCHO, ALTO = 1280, 452

# Altura (en la imagen original) desde donde empieza la banda que se usa
RECORTES = {
    "santa_ana": 360,       # calle central con la catedral y la alcaldía a los lados
    "san_salvador": 330,    # la plaza, con los palacios de columnas y la estatua
}


def main():
    destino = RAIZ / "assets" / "escenarios"
    destino.mkdir(parents=True, exist_ok=True)
    for nombre, desde in RECORTES.items():
        img = Image.open(RAIZ / "assets" / "images" / f"escenario_{nombre}.jpg").convert("RGB")
        escala = ANCHO / img.width
        alto_origen = round(ALTO / escala)
        desde = max(0, min(desde, img.height - alto_origen))
        banda = img.crop((0, desde, img.width, desde + alto_origen)).resize((ANCHO, ALTO), Image.LANCZOS)
        banda = ImageEnhance.Color(banda).enhance(0.92)          # un poquito menos saturado
        banda = ImageEnhance.Brightness(banda).enhance(0.94)     # para que resalten los personajes
        banda.save(destino / f"{nombre}.jpg", quality=86, optimize=True)
        print(f"{nombre}: banda y={desde}..{desde + alto_origen} -> assets/escenarios/{nombre}.jpg")


if __name__ == "__main__":
    main()
