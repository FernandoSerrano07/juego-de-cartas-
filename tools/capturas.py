"""Corre el juego real sin ventana, simula una partida y guarda capturas.

Usa exactamente el mismo código que main.py (misma lógica, mismos clics).
Uso:  python tools/capturas.py
Crea: docs/capturas/*.png
"""
import os
import sys
from pathlib import Path

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

import pygame  # noqa: E402

import main as juego  # noqa: E402

SALIDA = RAIZ / "docs" / "capturas"
DT = 1 / 60


def main():
    SALIDA.mkdir(parents=True, exist_ok=True)
    pygame.init()
    pantalla = pygame.display.set_mode((juego.W, juego.H))
    j = juego.Juego(juego.Recursos(), semilla=11)

    def correr(segundos):
        for _ in range(int(segundos / DT)):
            j.update(DT)

    def foto(nombre, mouse=(0, 0)):
        j.draw(pantalla, mouse)
        pygame.image.save(pantalla, str(SALIDA / nombre))
        print("captura:", nombre)

    def jugar(clave, x, y):
        """Hace lo mismo que el jugador: clic en la carta y clic en el campo."""
        i = juego.ORDEN.index(clave)
        j.click(juego.rect_carta(i).center)
        j.click((x, y))

    # 1. Pantalla de inicio
    correr(0.1)
    foto("1_inicio.png")
    j.click(juego.rect_escenario(0).center)          # Parque Libertad, Santa Ana

    # 2. Eligiendo carta: Don Lencho seleccionado, mouse sobre el campo
    correr(1.0)
    j.click(juego.rect_carta(juego.ORDEN.index("lencho")).center)
    foto("2_eligiendo.png", mouse=(420, 360))
    j.click((420, 360))

    # 3 y 4. El jugador sigue jugando: defiende cuando el rival entra a su lado
    # y si no, ataca por el centro. Se toma la captura de batalla en el primer
    # choque grande entre los dos equipos.
    import random
    rng = random.Random(5)
    siguiente = "cipitio"
    espera = 2.0
    batalla = False
    t = 1.0
    while j.estado == "jugando":
        espera -= 0.25
        if espera <= 0 and j.horchata[0] >= juego.PERSONAJES[siguiente]["costo"]:
            rivales = [u for u in j.unidades if u.equipo == 1 and u.viva and u.x < juego.W * 0.6]
            if rivales:
                o = min(rivales, key=lambda u: u.x)
                x, y = rng.uniform(330, 480), o.y
            else:
                x, y = rng.uniform(300, 560), rng.uniform(juego.Y_MIN + 10, juego.Y_MAX - 20)
            y = max(juego.Y_MIN, min(juego.Y_MAX, y))
            jugar(siguiente, int(x), int(y))
            siguiente = rng.choice(juego.ORDEN)
            espera = rng.uniform(1.0, 2.5)
        correr(0.25)
        t += 0.25
        if not batalla and t > 8:
            mios = [u for u in j.unidades if u.viva and u.equipo == 0]
            suyos = [u for u in j.unidades if u.viva and u.equipo == 1]
            cerca = sum(1 for a in mios for b in suyos if abs(a.x - b.x) + abs(a.y - b.y) < 150)
            if len(mios) >= 2 and len(suyos) >= 2 and cerca >= 2 and (j.efectos or j.proyectiles):
                foto("3_batalla.png")
                batalla = True
    if not batalla:
        foto("3_batalla.png")
    correr(1.2)
    foto("4_final.png")
    print("ganador:", {0: "jugador", 1: "CPU", None: "empate"}[j.ganador],
          "| casas:", j.torres[0].vida, j.torres[1].vida, "| tiempo restante:", round(j.tiempo))

    # 5. Una pelea en la Plaza Gerardo Barrios
    j = juego.Juego(juego.Recursos(), semilla=3)
    j.click(juego.rect_escenario(1).center)
    j.cpu.espera = 2.0
    antes = 0.0
    for momento, clave, x, y in ((0.5, "lencho", 470, 330), (3.0, "cipitio", 420, 420), (8.0, "siguanaba", 330, 300)):
        correr(momento - antes)
        antes = momento
        jugar(clave, x, y)
    for _ in range(40):
        correr(0.25)
        vivos = {u.equipo for u in j.unidades if u.viva}
        if len(vivos) == 2 and (j.efectos or j.proyectiles):
            break
    foto("5_san_salvador.png")
    pygame.quit()


if __name__ == "__main__":
    main()
