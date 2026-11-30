"""Convierte las imágenes de escenarios (Leonardo) en el fondo del campo de batalla.

El juego es vertical: el campo mide 720 x 916 (tu casa abajo, la del rival arriba).
De cada imagen se toma un recorte vertical con esa misma forma y se escala.

Uso:  python tools/preparar_escenarios.py
Lee:  assets/images/escenario_<nombre>.jpg
Crea: assets/escenarios/<nombre>.jpg
"""
from pathlib import Path

from PIL import Image, ImageEnhance

RAIZ = Path(__file__).resolve().parent.parent
ANCHO, ALTO = 720, 916

# Recorte en la imagen original: (centro horizontal, borde de arriba, ancho del recorte)
RECORTES = {
    "santa_ana": (512, 60, 720),       # la calle que sube por el centro, catedral y alcaldía a los lados
    "san_salvador": (512, 120, 720),   # la plaza hacia la estatua, con los palacios a los lados
}


def main():
    destino = RAIZ / "assets" / "escenarios"
    destino.mkdir(parents=True, exist_ok=True)
    for nombre, (cx, arriba, ancho) in RECORTES.items():
        img = Image.open(RAIZ / "assets" / "images" / f"escenario_{nombre}.jpg").convert("RGB")
        alto = round(ancho * ALTO / ANCHO)
        x0 = max(0, min(img.width - ancho, cx - ancho // 2))
        y0 = max(0, min(img.height - alto, arriba))
        recorte = img.crop((x0, y0, x0 + ancho, y0 + alto)).resize((ANCHO, ALTO), Image.LANCZOS)
        recorte = ImageEnhance.Color(recorte).enhance(0.92)
        recorte = ImageEnhance.Brightness(recorte).enhance(0.94)
        recorte.save(destino / f"{nombre}.jpg", quality=86, optimize=True)
        print(f"{nombre}: recorte x={x0}..{x0 + ancho} y={y0}..{y0 + alto} -> assets/escenarios/{nombre}.jpg")


if __name__ == "__main__":
    main()
