"""Graba un video corto de una pelea con el juego real (sin ventana).

Uso:  python tools/video.py
Crea: docs/pelea.mp4  (necesita ffmpeg)
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["JUEGO_PROGRESO"] = "no"

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

import numpy as np  # noqa: E402
import pygame  # noqa: E402

import main as juego  # noqa: E402

FPS = 30
SEGUNDOS = 9


SR = 22050


def leer_ogg(nombre):
    ruta = RAIZ / "assets" / "sounds" / f"{nombre}.ogg"
    crudo = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(ruta), "-f", "s16le", "-ac", "1",
                            "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(crudo, dtype=np.int16).astype(np.float32) / 32768


def armar_audio(eventos, segundos, destino):
    import wave
    pista = np.zeros(int(SR * segundos) + SR * 2, dtype=np.float32)
    musica = leer_ogg("musica") * 0.32
    for i in range(0, len(pista), len(musica)):
        pista[i:i + len(musica)] += musica[:len(pista) - i]
    cache = {}
    for t, nombre, vol in eventos:
        if nombre not in cache:
            cache[nombre] = leer_ogg(nombre)
        s = cache[nombre] * vol
        i = int(t * SR)
        pista[i:i + len(s)] += s[:len(pista) - i]
    pista = pista[:int(SR * segundos)]
    pista /= max(1.0, float(np.max(np.abs(pista))) / 0.95)
    with wave.open(str(destino), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((pista * 32767).astype(np.int16).tobytes())


def main():
    pygame.init()
    pantalla = pygame.display.set_mode((juego.W, juego.H))
    import progreso
    datos = progreso.datos_nuevos()
    datos["copas"] = 250                                  # todo desbloqueado
    j = juego.Juego(juego.Recursos(), semilla=4, prog=progreso.Progreso(datos, guardar=False))
    j.empezar(1)                                          # Parque Libertad, Santa Ana
    # Anotar cada sonido que pide el juego, para armar la pista de audio del video
    eventos = []
    reloj = {"t": 0.0, "ultimo": {}}

    def anotar(nombre, vol=1.0):
        if reloj["t"] - reloj["ultimo"].get(nombre, -1) < 0.07:
            return
        reloj["ultimo"][nombre] = reloj["t"]
        eventos.append((reloj["t"], nombre, vol))
    j.sonar = anotar

    j.cpu.espera = 1e9                      # la CPU no juega: armamos la escena a mano
    j.horchata = [20.0, 20.0]

    av = juego.y_avance
    # Dos parejas separadas para que se vea bien cada ataque
    j.desplegar("lencho", 0, 200, av(0.24))
    j.desplegar("cadejo", 1, 200, av(0.74))
    j.desplegar("cipitio", 0, 520, av(0.2))
    j.desplegar("siguanaba", 1, 520, av(0.84))

    carpeta = Path(tempfile.mkdtemp())
    for n in range(SEGUNDOS * FPS):
        for _ in range(2):
            j.update(1 / (FPS * 2))
            reloj["t"] += 1 / (FPS * 2)
        j.draw(pantalla, (0, 0))
        pygame.image.save(pantalla, str(carpeta / f"{n:04d}.png"))

    audio = carpeta / "audio.wav"
    armar_audio(eventos, SEGUNDOS, audio)
    destino = RAIZ / "docs" / "pelea.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(carpeta / "%04d.png"),
                    "-i", str(audio), "-vf", "scale=540:-2", "-c:v", "libx264", "-preset", "veryfast",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k", "-shortest", str(destino)], check=True)
    print("sonidos en el video:", len(eventos))
    print("video:", destino.relative_to(RAIZ), f"({destino.stat().st_size // 1024} KB)")
    print("cuadros en:", carpeta)


if __name__ == "__main__":
    main()
