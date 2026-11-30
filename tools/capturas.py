"""Corre el juego real sin ventana, recorre las pantallas, simula partidas y guarda capturas.

Usa exactamente el mismo código que main.py (misma lógica, mismos clics).
No toca tu progreso real: usa un progreso de prueba que no se guarda.
Uso:  python tools/capturas.py
Crea: docs/capturas/*.png
"""
import os
import random
import sys
from pathlib import Path

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["JUEGO_PROGRESO"] = "no"

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

import pygame  # noqa: E402

import main as juego  # noqa: E402
import progreso  # noqa: E402

SALIDA = RAIZ / "docs" / "capturas"
DT = 1 / 60


def main():
    SALIDA.mkdir(parents=True, exist_ok=True)
    for viejo in SALIDA.glob("*.png"):
        viejo.unlink()
    pygame.init()
    pantalla = pygame.display.set_mode((juego.W, juego.H))
    rec = juego.Recursos()

    # Un jugador que ya lleva rato jugando: 75 copas (abrió Santa Ana, no San Salvador ni el Cadejo)
    datos = progreso.datos_nuevos()
    datos.update(copas=75, monedas=230, victorias=5, partidas=8, racha=2, mejor_racha=3, record_copas=90,
                 cantaros=["barro", "pintado", "barro"])
    datos["personajes"]["lencho"] = {"nivel": 2, "cartas": 6}
    datos["personajes"]["cipitio"] = {"nivel": 1, "cartas": 5}
    prog = progreso.Progreso(datos, guardar=False)
    m = prog.misiones_de_hoy()
    m[0]["progreso"] = m[0]["meta"]
    m[1]["progreso"] = m[1]["meta"] // 2

    j = juego.Juego(rec, semilla=11, prog=prog)

    def correr(segundos):
        for _ in range(int(segundos / DT)):
            j.update(DT)

    def foto(nombre, mouse=(0, 0)):
        j.draw(pantalla, mouse)
        pygame.image.save(pantalla, str(SALIDA / nombre))
        print("captura:", nombre)

    def jugar(clave, x, y):
        i = juego.ORDEN.index(clave)
        j.click(juego.rect_carta(i).center)
        j.click((x, y))

    # Menú y pantallas
    correr(0.5)
    foto("1_menu.png")
    j.click(juego.BTN_PERSONAJES.center)
    foto("2_personajes.png")
    j.click(juego.BTN_VOLVER.center)
    j.click(juego.BTN_MISIONES.center)
    foto("3_misiones.png")
    j.click(juego.BTN_VOLVER.center)
    j.click(juego.BTN_CANTAROS.center)
    foto("4_cantaros.png")
    j.click(juego.rect_abrir(1).center)                 # el pintado
    correr(0.6)
    foto("5_cantaro_sacudiendo.png")
    correr(0.6)
    foto("6_cantaro_premio.png")
    while j.estado == "abriendo":
        j.click((0, 0))
        correr(0.3)
    j.click(juego.BTN_VOLVER.center)

    # Partida en el Parque Libertad
    j.click(juego.rect_arena(1).center)
    j.click(juego.BTN_PELEAR.center)
    correr(1.0)
    rng = random.Random(5)
    siguiente, espera, batalla, t = "lencho", 0.5, False, 0.0
    casa = False
    while j.estado == "jugando":
        espera -= 0.25
        if espera <= 0 and j.horchata[0] >= juego.PERSONAJES[siguiente]["costo"]:
            rivales = [u for u in j.unidades if u.equipo == 1 and u.viva and u.y > juego.y_avance(0.6)]
            if rivales:
                o = max(rivales, key=lambda u: u.y)
                x, y = o.x + rng.uniform(-40, 40), rng.uniform(juego.y_avance(0.38), juego.y_avance(0.26))
            else:
                x, y = rng.uniform(80, juego.W - 80), rng.uniform(juego.y_avance(0.32), juego.y_avance(0.14))
            x = max(juego.X_MIN, min(juego.X_MAX, x))
            jugar(siguiente, int(x), int(max(juego.CENTRO_Y + 30, min(juego.Y_MAX, y))))
            siguiente = rng.choice(["lencho", "cipitio", "siguanaba"])
            espera = rng.uniform(1.0, 2.5)
        correr(0.25)
        t += 0.25
        if not batalla and t > 8:
            mios = [u for u in j.unidades if u.viva and u.equipo == 0]
            suyos = [u for u in j.unidades if u.viva and u.equipo == 1]
            if len(mios) >= 2 and len(suyos) >= 2 and j.bocadillos and (j.efectos or j.proyectiles):
                foto("7_batalla.png")
                batalla = True
        if j.final_lento > 0 and not casa:
            foto("8_casa_cae.png")
            casa = True
    if not batalla:
        foto("7_batalla.png")
    correr(1.5)
    foto("9_final.png")
    print("ganador:", {0: "jugador", 1: "CPU", None: "empate"}[j.ganador], "| resumen:",
          {k: v for k, v in j.resumen.items() if k != "evento"})
    pygame.quit()


if __name__ == "__main__":
    main()
