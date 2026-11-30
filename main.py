"""Juego de cartas — prototipo.

Batallas en tiempo real con personajes de la mitología y la cultura popular
salvadoreña. El recurso para jugar cartas es el Fresco de Horchata.

Local:  python main.py
Web:    pygbag .   (ver README)
"""
import asyncio
import math
import os
import random

import sys

import pygame

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))     # para encontrar progreso.py
import progreso  # noqa: E402

# ── Ajustes generales ────────────────────────────────────────────────────────
W, H = 720, 1280                # vertical, como un teléfono parado
FPS = 60
BASE = os.path.dirname(os.path.abspath(__file__))

BARRA = 84                     # alto de la barra de arriba
CAMPO_TOP = BARRA              # el campo empieza debajo de la barra
CAMPO_BOT = 1000               # y termina encima del panel de cartas
CENTRO_Y = (CAMPO_TOP + CAMPO_BOT) // 2
LARGO = CAMPO_BOT - CAMPO_TOP  # largo del campo (tu casa abajo, la del rival arriba)
Y_MIN = CAMPO_TOP + 110        # hasta dónde pueden subir los pies de una unidad
Y_MAX = CAMPO_BOT - 10
X_MIN, X_MAX = 34, W - 34

HORCHATA_INICIAL = 5.0
HORCHATA_MAX = 10.0
HORCHATA_POR_SEG = 0.5         # +1 fresco cada 2 segundos
DURACION = 180                 # 3 minutos por partida
TORRE_VIDA = 2000
VISION = 260                   # distancia a la que una unidad persigue enemigos

COL = {
    "pasto": (78, 142, 64),
    "pasto2": (86, 152, 70),
    "camino": (200, 168, 120),
    "camino_borde": (168, 134, 92),
    "hud": (34, 24, 18),
    "panel": (42, 30, 22),
    "dorado": (246, 196, 72),
    "blanco": (250, 248, 240),
    "gris": (150, 140, 130),
    "oscuro": (24, 18, 14),
    "vos": (70, 200, 90),
    "rival": (226, 70, 60),
    "horchata": (236, 214, 176),
    "horchata_osc": (92, 70, 48),
    "canela": (150, 92, 48),
    "lento": (170, 90, 230),
}
COLOR_EQUIPO = (COL["vos"], COL["rival"])

# ── Personajes ───────────────────────────────────────────────────────────────
# vel en píxeles por segundo, cadencia en segundos entre ataques.
#
# Animación de ataque: "cuadros" son poses clave
#   (momento 0-1, inclinación en grados, avance x, altura y, escala x, escala y)
# La inclinación positiva es hacia el enemigo. "golpes" son los momentos de la
# animación en que el ataque pega (el daño se reparte entre ellos).
PERSONAJES = {
    "cipitio": dict(
        nombre="El Cipitío", costo=2, vida=300, dano=55, vel=95, rango=110,
        cadencia=0.9, alto=74, rol="Tira ceniza que ciega", color=(240, 190, 70),
        fondo=(120, 84, 40), ataque="ceniza", andar="salta", voz="risa",
        dur_ataque=0.42, golpes=(0.55,),
        cuadros=((0, 0, 0, 0, 1, 1), (0.45, -20, -6, 0, 0.94, 1.08),
                 (0.6, 16, 10, -8, 1.06, 0.94), (1, 0, 0, 0, 1, 1)),
    ),
    "siguanaba": dict(
        nombre="La Siguanaba", costo=4, vida=480, dano=85, vel=48, rango=170,
        cadencia=1.6, alto=100, rol="Fuego verde que frena", color=(140, 235, 70),
        fondo=(40, 64, 40), ataque="fuego", andar="flota", voz="lamento",
        dur_ataque=0.7, golpes=(0.62,),
        cuadros=((0, 0, 0, 0, 1, 1), (0.5, -8, -4, -18, 0.93, 1.12),
                 (0.64, 14, 12, -8, 1.06, 0.95), (1, 0, 0, 0, 1, 1)),
    ),
    "cadejo": dict(
        nombre="El Cadejo Negro", costo=5, vida=1100, dano=120, vel=42, rango=40,
        cadencia=1.7, alto=106, rol="Zarpazos dobles", color=(235, 60, 50),
        fondo=(56, 34, 44), ataque="zarpazo", andar="galope", voz="grunido",
        dur_ataque=0.8, golpes=(0.47, 0.7),
        cuadros=((0, 0, 0, 0, 1, 1), (0.3, -12, -10, 0, 1.1, 0.86),
                 (0.45, 20, 30, -16, 0.95, 1.08), (0.56, 6, 24, 0, 1.06, 0.94),
                 (0.68, 24, 32, -6, 0.97, 1.05), (1, 0, 0, 0, 1, 1)),
    ),
    "lencho": dict(
        nombre="Don Lencho", costo=3, vida=520, dano=66, vel=62, rango=42,
        cadencia=0.75, alto=94, rol="Machetazos sin parar", color=(225, 230, 240),
        fondo=(92, 62, 40), ataque="machete", andar="pesado", voz="cae",
        dur_ataque=0.55, golpes=(0.56,),
        cuadros=((0, 0, 0, 0, 1, 1), (0.45, -26, -6, 0, 0.97, 1.09),
                 (0.58, 30, 14, 0, 1.07, 0.91), (0.75, 18, 8, 0, 1.02, 0.97),
                 (1, 0, 0, 0, 1, 1)),
    ),
}
ORDEN = ["cipitio", "siguanaba", "cadejo", "lencho"]


def interpolar(cuadros, k):
    """Pose intermedia entre cuadros clave, con arranque y frenado suaves."""
    k = max(0.0, min(1.0, k))
    for a, b in zip(cuadros, cuadros[1:]):
        if k <= b[0]:
            f = (k - a[0]) / (b[0] - a[0]) if b[0] > a[0] else 1.0
            f = f * f * (3 - 2 * f)
            return [a[i] + (b[i] - a[i]) * f for i in range(1, 6)]
    return list(cuadros[-1][1:])

# Escenarios: (clave, lugar, ciudad). La imagen va en assets/escenarios/<clave>.jpg;
# "potrero" es el campo dibujado por código.
ESCENARIOS = [
    ("potrero", "El potrero", "Campo"),
    ("santa_ana", "Parque Libertad", "Santa Ana"),
    ("san_salvador", "Plaza Gerardo Barrios", "San Salvador"),
]

FRASES = {
    "lencho": ["¡Ahí te va!", "¡A la gran!", "¡Quitate, cipote!", "¡Machetazo!"],
    "cipitio": ["¡Jijiji!", "¡Ceniza pa' vos!", "¿Me buscabas?"],
    "siguanaba": ["¿Dónde está mi hijo?", "¡Vení pa'cá!", "¡Uuuuuh!"],
    "cadejo": ["¡Grrrr!", "¡Auuuuu!"],
}
FRASES_GANAR = ["¡Qué chivo!", "¡Vaya pues!", "¡A la gran, qué tal!"]
FRASES_PERDER = ["¡Puchica!", "¡Ni modo!", "¡Púchica, casi!"]


# ── Posiciones de los botones de las pantallas ──────────────────────────────
def rect_arena(i):
    return pygame.Rect(20, 396 + i * 158, W - 40, 146)


BTN_PERSONAJES = pygame.Rect(20, 886, 216, 100)
BTN_MISIONES = pygame.Rect(252, 886, 216, 100)
BTN_CANTAROS = pygame.Rect(484, 886, 216, 100)
BTN_PELEAR = pygame.Rect(20, 1010, W - 40, 140)
BTN_VOLVER = pygame.Rect(20, 1196, 230, 68)
BTN_FIN_ABRIR = pygame.Rect(20, 1090, 330, 90)
BTN_FIN_SEGUIR = pygame.Rect(370, 1090, 330, 90)


def rect_ficha(i):
    return pygame.Rect(20 + (i % 2) * 350, 100 + (i // 2) * 448, 330, 430)


def rect_mejorar(i):
    r = rect_ficha(i)
    return pygame.Rect(r.x + 18, r.bottom - 66, r.w - 36, 52)


def rect_mision(i):
    return pygame.Rect(20, 104 + i * 196, W - 40, 176)


def rect_cobrar(i):
    r = rect_mision(i)
    return pygame.Rect(r.right - 210, r.bottom - 74, 190, 56)


def rect_slot(i):
    return pygame.Rect(20 + (i % 2) * 350, 104 + (i // 2) * 424, 330, 404)


def rect_abrir(i):
    r = rect_slot(i)
    return pygame.Rect(r.x + 30, r.bottom - 78, r.w - 60, 58)


# Panel de cartas (abajo)
CARTA_W, CARTA_H, CARTA_SEP = 162, 196, 12
CARTAS_X = (W - 4 * CARTA_W - 3 * CARTA_SEP) // 2
CARTAS_Y = CAMPO_BOT + 72


def rect_carta(i):
    return pygame.Rect(CARTAS_X + i * (CARTA_W + CARTA_SEP), CARTAS_Y, CARTA_W, CARTA_H)


def zona_valida(equipo, x, y):
    """Cada quien suelta personajes en su mitad: vos abajo, el rival arriba."""
    if not (X_MIN <= x <= X_MAX and Y_MIN <= y <= Y_MAX):
        return False
    if equipo == 0:
        return y >= CENTRO_Y + 20
    return y <= CENTRO_Y - 20


def y_avance(avance):
    """Altura en el campo según qué tan lejos de TU casa (0 = tu casa, 1 = la del rival)."""
    return CAMPO_BOT - avance * LARGO


# ── Texto (con borde y caché) ────────────────────────────────────────────────
class Textos:
    def __init__(self):
        self.fuentes = {}
        self.cache = {}

    def fuente(self, tam):
        if tam not in self.fuentes:
            self.fuentes[tam] = pygame.font.Font(None, tam)
        return self.fuentes[tam]

    def render(self, texto, tam, color, borde=COL["oscuro"], grosor=2):
        clave = (texto, tam, color, borde, grosor)
        s = self.cache.get(clave)
        if s is None:
            f = self.fuente(tam)
            base = f.render(texto, True, color)
            if borde:
                w, h = base.get_size()
                s = pygame.Surface((w + 2 * grosor, h + 2 * grosor), pygame.SRCALPHA)
                sombra = f.render(texto, True, borde)
                for dx in (-grosor, 0, grosor):
                    for dy in (-grosor, 0, grosor):
                        if dx or dy:
                            s.blit(sombra, (dx + grosor, dy + grosor))
                s.blit(base, (grosor, grosor))
            else:
                s = base
            if len(self.cache) > 800:
                self.cache.clear()
            self.cache[clave] = s
        return s

    def dibujar(self, surf, texto, tam, color, pos, ancla="center", **kw):
        s = self.render(texto, tam, color, **kw)
        r = s.get_rect(**{ancla: pos})
        surf.blit(s, r)
        return r


# ── Dibujos auxiliares ───────────────────────────────────────────────────────
def dibujar_taza(surf, cx, cy, s):
    """Vaso de fresco de horchata con pajilla."""
    pajilla = [(cx + 0.05 * s, cy - 0.3 * s), (cx + 0.35 * s, cy - 0.95 * s)]
    pygame.draw.line(surf, (214, 60, 60), pajilla[0], pajilla[1], max(2, int(s * 0.12)))
    pts = [(cx - 0.45 * s, cy - 0.55 * s), (cx + 0.45 * s, cy - 0.55 * s),
           (cx + 0.33 * s, cy + 0.6 * s), (cx - 0.33 * s, cy + 0.6 * s)]
    pygame.draw.polygon(surf, COL["horchata"], pts)
    pygame.draw.ellipse(surf, (250, 238, 214),
                        (cx - 0.45 * s, cy - 0.66 * s, 0.9 * s, 0.24 * s))
    for dx, dy in ((-0.15, -0.1), (0.12, 0.15), (-0.05, 0.35), (0.18, -0.25)):
        pygame.draw.circle(surf, COL["canela"], (cx + dx * s, cy + dy * s), max(1, s * 0.05))
    pygame.draw.polygon(surf, COL["horchata_osc"], pts, 2)


def dibujar_bocina(surf, cx, cy, mudo):
    pygame.draw.circle(surf, (60, 46, 36), (cx, cy), 20)
    pygame.draw.circle(surf, COL["dorado"], (cx, cy), 20, 2)
    pygame.draw.polygon(surf, COL["blanco"], [(cx - 10, cy - 4), (cx - 5, cy - 4), (cx + 2, cy - 10),
                                              (cx + 2, cy + 10), (cx - 5, cy + 4), (cx - 10, cy + 4)])
    if mudo:
        pygame.draw.line(surf, COL["rival"], (cx + 5, cy - 6), (cx + 13, cy + 6), 3)
        pygame.draw.line(surf, COL["rival"], (cx + 13, cy - 6), (cx + 5, cy + 6), 3)
    else:
        pygame.draw.arc(surf, COL["blanco"], (cx - 2, cy - 7, 12, 14), -1.0, 1.0, 2)
        pygame.draw.arc(surf, COL["blanco"], (cx - 2, cy - 12, 18, 24), -1.0, 1.0, 2)


def dibujar_copa(surf, cx, cy, s, color=None):
    color = color or COL["dorado"]
    pygame.draw.polygon(surf, color, [(cx - 0.5 * s, cy - 0.55 * s), (cx + 0.5 * s, cy - 0.55 * s),
                                      (cx + 0.3 * s, cy + 0.1 * s), (cx - 0.3 * s, cy + 0.1 * s)])
    pygame.draw.circle(surf, color, (cx, cy - 0.1 * s), 0.38 * s)
    for lado in (-1, 1):
        pygame.draw.circle(surf, color, (cx + lado * 0.5 * s, cy - 0.3 * s), 0.18 * s, max(2, int(s * 0.08)))
    pygame.draw.rect(surf, color, (cx - 0.08 * s, cy + 0.1 * s, 0.16 * s, 0.3 * s))
    pygame.draw.rect(surf, color, (cx - 0.32 * s, cy + 0.38 * s, 0.64 * s, 0.16 * s), border_radius=2)
    pygame.draw.circle(surf, (255, 240, 170), (cx - 0.15 * s, cy - 0.3 * s), max(1, 0.08 * s))


def dibujar_moneda(surf, cx, cy, s):
    pygame.draw.circle(surf, (190, 130, 30), (cx, cy), s * 0.55)
    pygame.draw.circle(surf, (250, 200, 60), (cx, cy), s * 0.48)
    pygame.draw.circle(surf, (220, 160, 40), (cx, cy), s * 0.32, max(1, int(s * 0.07)))
    pygame.draw.circle(surf, (255, 240, 170), (cx - s * 0.18, cy - s * 0.18), max(1, s * 0.08))


def dibujar_candado(surf, cx, cy, s):
    pygame.draw.circle(surf, (200, 200, 210), (cx, cy - 0.25 * s), 0.3 * s, max(2, int(s * 0.1)))
    pygame.draw.rect(surf, (230, 190, 70), (cx - 0.45 * s, cy - 0.2 * s, 0.9 * s, 0.7 * s), border_radius=4)
    pygame.draw.circle(surf, (60, 40, 20), (cx, cy + 0.1 * s), 0.1 * s)


COLORES_CANTARO = {
    "barro": ((176, 98, 56), (140, 72, 40), (220, 150, 100)),
    "pintado": ((60, 120, 190), (230, 230, 220), (240, 90, 70)),
    "oro": ((240, 190, 60), (200, 140, 30), (255, 245, 180)),
}


def dibujar_cantaro(surf, cx, cy, s, tipo="barro", giro=0.0):
    """Cántaro de barro (o pintado, o de oro). s = alto aproximado."""
    base, franja, brillo = COLORES_CANTARO.get(tipo, COLORES_CANTARO["barro"])
    capa = pygame.Surface((int(s * 1.2), int(s * 1.3)), pygame.SRCALPHA)
    w, h = capa.get_size()
    x0 = w / 2
    pygame.draw.ellipse(capa, base, (x0 - s * 0.5, h * 0.3, s, s * 0.85))                       # panza
    pygame.draw.rect(capa, base, (x0 - s * 0.18, h * 0.12, s * 0.36, s * 0.3))                  # cuello
    pygame.draw.ellipse(capa, franja, (x0 - s * 0.26, h * 0.07, s * 0.52, s * 0.14))            # boca
    pygame.draw.ellipse(capa, (50, 30, 20), (x0 - s * 0.18, h * 0.09, s * 0.36, s * 0.08))
    pygame.draw.arc(capa, franja, (x0 - s * 0.46, h * 0.42, s * 0.92, s * 0.5), math.pi * 1.1, math.pi * 1.9, max(2, int(s * 0.07)))
    if tipo == "pintado":
        for i in range(5):
            px = x0 - s * 0.24 + i * s * 0.12
            pygame.draw.circle(capa, brillo, (px, h * 0.56), s * 0.04)
            pygame.draw.circle(capa, (250, 220, 90), (px + s * 0.06, h * 0.64), s * 0.025)
    luz = (255, 255, 255, 90) if tipo != "oro" else (255, 250, 220, 140)
    pygame.draw.ellipse(capa, luz, (x0 - s * 0.34, h * 0.42, s * 0.13, s * 0.26))              # brillo
    if giro:
        capa = pygame.transform.rotozoom(capa, giro, 1.0)
    surf.blit(capa, capa.get_rect(center=(cx, cy)))


def dibujar_boton(surf, txt, r, texto, activo=True, color=None, tam=30, sub=None):
    color = color or COL["dorado"]
    fondo = color if activo else (80, 72, 64)
    sombra = tuple(max(0, c - 70) for c in fondo)
    pygame.draw.rect(surf, sombra, r.move(0, 5), border_radius=14)
    pygame.draw.rect(surf, fondo, r, border_radius=14)
    pygame.draw.rect(surf, (25, 16, 10), r, 3, border_radius=14)
    letra = (40, 24, 12) if activo and color == COL["dorado"] else COL["blanco"]
    if sub:
        txt.dibujar(surf, texto, tam, letra, (r.centerx, r.centery - 12), borde=None)
        txt.dibujar(surf, sub, 22, letra, (r.centerx, r.centery + 20), borde=None)
    else:
        txt.dibujar(surf, texto, tam, letra, r.center, borde=None)


def dibujar_insignia(surf, txt, x, y, n):
    pygame.draw.circle(surf, (220, 50, 50), (x, y), 16)
    pygame.draw.circle(surf, COL["blanco"], (x, y), 16, 2)
    txt.dibujar(surf, str(n), 24, COL["blanco"], (x, y + 1), borde=None)


def barra(surf, x, y, w, h, ratio, color, fondo=(30, 22, 18)):
    pygame.draw.rect(surf, fondo, (x - 1, y - 1, w + 2, h + 2), border_radius=3)
    if ratio > 0:
        pygame.draw.rect(surf, color, (x, y, max(1, int(w * ratio)), h), border_radius=3)


def marco(s):
    """Barra de arriba y panel de abajo, iguales en todos los escenarios."""
    for x in range(10, W, 22):                                      # línea del centro
        pygame.draw.line(s, (235, 235, 220), (x, CENTRO_Y), (x + 10, CENTRO_Y), 2)
    pygame.draw.rect(s, COL["hud"], (0, 0, W, CAMPO_TOP))
    pygame.draw.rect(s, COL["panel"], (0, CAMPO_BOT, W, H - CAMPO_BOT))
    pygame.draw.line(s, COL["dorado"], (0, CAMPO_BOT), (W, CAMPO_BOT), 3)
    pygame.draw.line(s, COL["dorado"], (0, CAMPO_TOP), (W, CAMPO_TOP), 2)
    return s


def crear_fondo(imagen=None):
    s = pygame.Surface((W, H))
    if imagen is not None:
        s.fill(COL["hud"])
        s.blit(imagen, (0, CAMPO_TOP))
        return marco(s)
    rng = random.Random(3)
    s.fill(COL["pasto"])
    for i, y in enumerate(range(CAMPO_TOP, CAMPO_BOT, 80)):
        if i % 2:
            pygame.draw.rect(s, COL["pasto2"], (0, y, W, 80))
    # Florecitas
    for _ in range(140):
        x = rng.randint(0, W)
        y = rng.randint(CAMPO_TOP + 6, CAMPO_BOT - 6)
        if abs(x - W // 2) < 70:
            continue
        c = rng.choice([(250, 230, 90), (250, 250, 250), (240, 120, 160), (120, 190, 80)])
        pygame.draw.circle(s, c, (x, y), rng.choice([2, 2, 3]))
    # Camino de tierra de abajo hacia arriba
    izq, der = [], []
    for y in range(CAMPO_TOP - 40, CAMPO_BOT + 41, 40):
        ola = math.sin(y / 140) * 8
        izq.append((W // 2 - 62 + ola, y))
        der.append((W // 2 + 62 + ola * 0.6, y))
    pygame.draw.polygon(s, COL["camino"], izq + der[::-1])
    pygame.draw.lines(s, COL["camino_borde"], False, izq, 4)
    pygame.draw.lines(s, COL["camino_borde"], False, der, 4)
    for _ in range(80):
        x = rng.randint(W // 2 - 50, W // 2 + 40)
        y = rng.randint(CAMPO_TOP, CAMPO_BOT)
        pygame.draw.ellipse(s, (182, 150, 106), (x, y, rng.randint(6, 14), rng.randint(4, 8)))
    # Árboles a los lados
    for y in range(CAMPO_TOP + 60, CAMPO_BOT, 150):
        for x in (rng.randint(14, 40), W - rng.randint(14, 40)):
            yy = y + rng.randint(-20, 20)
            pygame.draw.rect(s, (96, 64, 40), (x - 5, yy, 10, 26))
            for dx, dy, r, c in ((-16, -4, 22, (44, 96, 46)), (16, -4, 22, (44, 96, 46)),
                                 (0, -18, 26, (54, 112, 52)), (-6, -24, 12, (78, 140, 70))):
                pygame.draw.circle(s, c, (x + dx, yy + dy), r)
    return marco(s)


# ── Sonidos ──────────────────────────────────────────────────────────────────
class Sonidos:
    """Efectos y música. Si no hay audio (o falta un archivo) el juego sigue sin sonido."""

    NOMBRES = ("carta", "sin_horchata", "cae", "machete", "zarpazo", "grunido", "ceniza", "risa",
               "fuego", "lamento", "piedra", "golpe", "muere", "casa_cae", "victoria", "derrota",
               "cuete", "romper", "premio", "copas")

    def __init__(self):
        self.ok = False
        self.mudo = False
        self.sonidos = {}
        self.musica = None
        self.canal_musica = None
        self.ultimo = {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(44100, -16, 2, 512)
            pygame.mixer.set_num_channels(24)
            carpeta = os.path.join(BASE, "assets", "sounds")
            for nombre in self.NOMBRES:
                ruta = os.path.join(carpeta, f"{nombre}.ogg")
                if os.path.exists(ruta):
                    self.sonidos[nombre] = pygame.mixer.Sound(ruta)
            ruta = os.path.join(carpeta, "musica.ogg")
            if os.path.exists(ruta):
                self.musica = pygame.mixer.Sound(ruta)
                self.musica.set_volume(0.32)
            self.ok = True
        except Exception as e:      # sin tarjeta de sonido, navegador sin permiso, etc.
            print("Sin sonido:", e)

    def __call__(self, nombre, vol=1.0):
        if not self.ok or self.mudo or nombre not in self.sonidos:
            return
        ahora = pygame.time.get_ticks()
        if ahora - self.ultimo.get(nombre, -1000) < 70:     # que no se amontonen
            return
        self.ultimo[nombre] = ahora
        canal = self.sonidos[nombre].play()
        if canal:
            canal.set_volume(vol)

    def tocar_musica(self):
        if self.ok and self.musica and not self.mudo:
            if self.canal_musica is None or not self.canal_musica.get_busy():
                self.canal_musica = self.musica.play(loops=-1)

    def alternar(self):
        self.mudo = not self.mudo
        if self.mudo:
            if self.ok:
                pygame.mixer.stop()
            self.canal_musica = None
        else:
            self.tocar_musica()


# ── Recursos (imágenes, fuentes) ─────────────────────────────────────────────
class Recursos:
    def __init__(self):
        self.txt = Textos()
        self.sprites, self.destellos, self.fantasmas = {}, {}, {}
        self.cache_pose = {}
        self.retratos, self.grandes, self.sombras = {}, {}, {}
        self.medianos, self.siluetas, self.retratos_gris = {}, {}, {}
        self.chicos, self.siluetas_chicas = {}, {}
        for clave, d in PERSONAJES.items():
            ruta = os.path.join(BASE, "assets", "sprites", f"{clave}.png")
            img = pygame.image.load(ruta).convert_alpha()
            iw, ih = img.get_size()

            alto = d["alto"]
            base = pygame.transform.smoothscale(img, (round(iw * alto / ih), alto))
            volteado = pygame.transform.flip(base, True, False)
            self.sprites[clave] = (base, volteado)
            self.destellos[clave] = (self._destello(base), self._destello(volteado))
            fantasma = base.copy()
            fantasma.set_alpha(150)
            self.fantasmas[clave] = fantasma

            rh = 136
            rw = round(iw * rh / ih)
            if rw > 150:
                rw, rh = 150, round(ih * 150 / iw)
            self.retratos[clave] = pygame.transform.smoothscale(img, (rw, rh))
            self.grandes[clave] = pygame.transform.smoothscale(img, (round(iw * 200 / ih), 200))
            self.medianos[clave] = pygame.transform.smoothscale(img, (round(iw * 170 / ih), 170))
            self.chicos[clave] = pygame.transform.smoothscale(img, (round(iw * 130 / ih), 130))
            silueta_chica = self.chicos[clave].copy()
            silueta_chica.fill((24, 20, 18, 255), special_flags=pygame.BLEND_RGBA_MIN)
            self.siluetas_chicas[clave] = silueta_chica
            silueta = self.medianos[clave].copy()
            silueta.fill((24, 20, 18, 255), special_flags=pygame.BLEND_RGBA_MIN)
            self.siluetas[clave] = silueta
            self.retratos_gris[clave] = self.retratos[clave].copy()
            self.retratos_gris[clave].fill((70, 64, 60, 255), special_flags=pygame.BLEND_RGBA_MIN)

            sw = int(base.get_width() * 0.75)
            sombra = pygame.Surface((sw, 16), pygame.SRCALPHA)
            pygame.draw.ellipse(sombra, (0, 0, 0, 80), sombra.get_rect())
            self.sombras[clave] = sombra

        self.fondos, self.miniaturas = {}, {}
        alto_campo = CAMPO_BOT - CAMPO_TOP
        for clave, _, _ in ESCENARIOS:
            ruta = os.path.join(BASE, "assets", "escenarios", f"{clave}.jpg")
            imagen = pygame.image.load(ruta).convert() if os.path.exists(ruta) else None
            fondo = crear_fondo(imagen)
            self.fondos[clave] = fondo
            campo = fondo.subsurface((0, CAMPO_TOP, W, alto_campo))
            self.miniaturas[clave] = pygame.transform.smoothscale(campo, (100, round(100 * alto_campo / W)))
        self.velo = pygame.Surface((W, H), pygame.SRCALPHA)
        self.velo.fill((10, 6, 4, 170))
        alto_campo = CAMPO_BOT - CAMPO_TOP
        self.zona_ok = pygame.Surface((W, CAMPO_BOT - CENTRO_Y), pygame.SRCALPHA)
        self.zona_ok.fill((90, 230, 110, 45))
        self.zona_no = pygame.Surface((W, CENTRO_Y - CAMPO_TOP), pygame.SRCALPHA)
        self.zona_no.fill((200, 40, 40, 55))
        self.noche = pygame.Surface((W, CAMPO_BOT - CAMPO_TOP), pygame.SRCALPHA)
        self.noche.fill((20, 20, 70, 90))
        self.velo_claro = pygame.Surface((W, H), pygame.SRCALPHA)
        self.velo_claro.fill((10, 6, 4, 120))
        self.blanco = pygame.Surface((W, H))
        self.blanco.fill((255, 255, 255))
        self.carta_apagada = pygame.Surface((CARTA_W, CARTA_H), pygame.SRCALPHA)
        self.carta_apagada.fill((0, 0, 0, 130))

        self.snd = Sonidos()

    @staticmethod
    def _destello(s):
        """El personaje con un brillo blanco encima (cuando recibe un golpe)."""
        blanco = s.copy()
        blanco.fill((255, 255, 255, 0), special_flags=pygame.BLEND_RGBA_MAX)
        blanco.set_alpha(85)
        res = s.copy()
        res.blit(blanco, (0, 0))
        return res

    def pose(self, clave, equipo, ang, sx, sy, destello):
        """Sprite inclinado y estirado. Se guarda en caché para no recalcularlo
        en cada cuadro (importante para que no se trabe en el navegador).
        Devuelve la imagen y la distancia del centro de la imagen a los pies."""
        qa = int(round(ang / 2.0)) * 2
        qx = round(sx * 25) / 25
        qy = round(sy * 25) / 25
        clave_cache = (clave, equipo, qa, qx, qy, destello)
        res = self.cache_pose.get(clave_cache)
        if res is None:
            base = (self.destellos if destello else self.sprites)[clave][equipo]
            w = max(1, int(base.get_width() * qx))
            h = max(1, int(base.get_height() * qy))
            img = base if (w, h) == base.get_size() else pygame.transform.smoothscale(base, (w, h))
            giro = -qa if equipo == 0 else qa      # pygame gira en contra del reloj
            if giro:
                img = pygame.transform.rotozoom(img, giro, 1.0)
            a = math.radians(giro)
            res = (img, (h / 2 * math.sin(a), h / 2 * math.cos(a)))
            if len(self.cache_pose) > 700:
                self.cache_pose.clear()
            self.cache_pose[clave_cache] = res
        return res


# ── Partículas y efectos ─────────────────────────────────────────────────────
class Particula:
    def __init__(self, x, y, color, vx=None, vy=None, vida=0.5, tam=5, gravedad=420, crece=False):
        self.x, self.y = x, y
        self.color = color
        self.vx = random.uniform(-160, 160) if vx is None else vx
        self.vy = random.uniform(-220, -40) if vy is None else vy
        self.vida = self.max = vida
        self.tam = tam
        self.gravedad = gravedad
        self.crece = crece

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vy += self.gravedad * dt
        self.vida -= dt
        return self.vida > 0

    def draw(self, surf):
        k = self.vida / self.max
        r = self.tam * ((2 - k) if self.crece else k)
        if r >= 1:
            pygame.draw.circle(surf, self.color, (int(self.x), int(self.y)), int(r))


def humo(x, y, n=6, color=(70, 66, 74)):
    return [Particula(x + random.uniform(-10, 10), y + random.uniform(-6, 6), color,
                      vx=random.uniform(-30, 30), vy=random.uniform(-70, -30),
                      vida=random.uniform(0.5, 0.9), tam=random.uniform(5, 9),
                      gravedad=-20, crece=True) for _ in range(n)]


def chispas(x, y, color, n=10, fuerza=1.0):
    return [Particula(x, y, color, vx=random.uniform(-180, 180) * fuerza,
                      vy=random.uniform(-240, -20) * fuerza,
                      vida=random.uniform(0.25, 0.5), tam=random.uniform(3, 6))
            for _ in range(n)]


class Efecto:
    """Golpes visuales que duran un instante: machetazo, zarpazo, aro."""

    def __init__(self, tipo, x, y, direccion=1, color=(255, 255, 255), dur=0.22, espejo=False):
        self.tipo, self.x, self.y = tipo, x, y
        self.dir = direccion
        self.color = color
        self.espejo = espejo
        self.t = self.dur = dur

    def update(self, dt):
        self.t -= dt
        return self.t > 0

    def draw(self, surf):
        k = 1 - self.t / self.dur           # 0 -> 1
        x, y = int(self.x), int(self.y)
        if self.tipo == "machete":
            # Media luna que baja de arriba-atrás hacia abajo-adelante
            barrido = min(1.0, k * 2.2)
            fin = 150 - 210 * barrido
            ini = min(150, fin + 110)
            if self.dir < 0:
                ini, fin = 180 - fin, 180 - ini
            desvanece = 1 - max(0.0, (k - 0.45) / 0.55)
            for r, ancho, col in ((52, 10, (150, 160, 175)), (46, 6, self.color), (40, 3, (255, 255, 255))):
                g = max(1, int(ancho * desvanece))
                rect = pygame.Rect(x - r, y - r + 10, 2 * r, 2 * r)
                pygame.draw.arc(surf, col, rect, math.radians(min(ini, fin)), math.radians(max(ini, fin)), g)
        elif self.tipo == "zarpazo":
            largo = 64 * min(1.0, k * 4)
            grosor = max(2, int(9 * (1 - k)))
            inclin = -1 if self.espejo else 1
            for i in (-1, 0, 1):
                x0 = x - 22 * inclin + i * 13
                y0 = y - 34 + abs(i) * 4
                x1 = x0 + 34 * inclin * (largo / 64)
                y1 = y0 + largo
                pygame.draw.line(surf, (150, 20, 20), (x0, y0), (x1, y1), grosor + 4)
                pygame.draw.line(surf, self.color, (x0, y0), (x1, y1), grosor)
                pygame.draw.line(surf, (255, 230, 220), (x0, y0), (x1, y1), max(1, grosor // 3))
        elif self.tipo == "aro":
            r = int(10 + 50 * k)
            pygame.draw.ellipse(surf, self.color, (x - r, y - r * 0.4, 2 * r, r * 0.8), max(1, int(5 * (1 - k))))


class TextoFlotante:
    def __init__(self, x, y, texto, color, tam=28):
        self.x, self.y = x, y
        self.texto, self.color, self.tam = texto, color, tam
        self.t = 0.8

    def update(self, dt):
        self.t -= dt
        self.y -= 45 * dt
        return self.t > 0

    def draw(self, surf, txt):
        txt.dibujar(surf, self.texto, self.tam, self.color, (int(self.x), int(self.y)))


class Proyectil:
    """Algo que vuela hacia un objetivo:
    - fuego:  bola de fuego verde de la Siguanaba (frena al que golpea)
    - ceniza: puñado de ceniza del Cipitío (vuela en curva y ciega)
    - piedra: lo que tiran las casas
    """

    VEL = {"fuego": 360, "ceniza": 330, "piedra": 420}

    def __init__(self, x, y, objetivo, dano, tipo="fuego", equipo=0):
        self.x, self.y = x, y
        self.equipo = equipo
        self.obj = objetivo
        self.dano = dano
        self.tipo = tipo
        self.vel = self.VEL[tipo]
        self.t = 0
        self.d0 = None
        self.arco = 0.0

    def update(self, dt, juego):
        self.t += dt
        tx, ty = self.obj.punto_golpe()
        dx, dy = tx - self.x, ty - self.y
        d = math.hypot(dx, dy)
        if self.d0 is None:
            self.d0 = max(d, 1)
        if d < 14 or not self.obj.viva:
            self.impacto(juego)
            return False
        self.x += dx / d * self.vel * dt
        self.y += dy / d * self.vel * dt
        if self.tipo in ("ceniza", "piedra"):
            avance = max(0.0, min(1.0, 1 - d / self.d0))
            self.arco = math.sin(math.pi * avance) * (34 if self.tipo == "ceniza" else 22)
        vy = self.y - self.arco
        if self.tipo == "fuego" and random.random() < 0.8:
            juego.particulas.append(Particula(self.x, vy, (110, 210, 50), vx=random.uniform(-20, 20),
                                              vy=random.uniform(-20, 20), vida=0.3, tam=5, gravedad=0))
        elif self.tipo == "ceniza" and random.random() < 0.9:
            gris = random.choice([(150, 146, 140), (115, 110, 106), (185, 180, 172)])
            juego.particulas.append(Particula(self.x, vy, gris, vx=random.uniform(-25, 25),
                                              vy=random.uniform(-15, 25), vida=0.45, tam=4, gravedad=30))
        return True

    def impacto(self, juego):
        vivo = self.obj.viva
        if vivo:
            self.obj.recibir(self.dano, juego)
        if self.tipo == "fuego":
            if vivo and isinstance(self.obj, Unidad):
                self.obj.lento = 2.0
                if self.equipo == 0:
                    juego.estad["frenados"] += 1
            juego.particulas += chispas(self.x, self.y, PERSONAJES["siguanaba"]["color"], 14)
        elif self.tipo == "ceniza":
            if vivo and isinstance(self.obj, Unidad):
                self.obj.ciego = 1.8
                if self.equipo == 0:
                    juego.estad["cegados"] += 1
            for _ in range(12):     # polvito de ceniza que se dispersa
                juego.particulas.append(Particula(
                    self.x, self.y, random.choice([(170, 165, 158), (125, 120, 114), (200, 196, 188)]),
                    vx=random.uniform(-90, 90), vy=random.uniform(-90, 10),
                    vida=random.uniform(0.3, 0.6), tam=random.uniform(2.5, 4.5), gravedad=60))
        else:
            juego.particulas += chispas(self.x, self.y, (150, 130, 110), 6)
            juego.sonar("piedra", 0.5)

    def draw(self, surf):
        x, y = int(self.x), int(self.y - self.arco)
        if self.tipo == "fuego":
            r = 9 + math.sin(self.t * 25) * 1.5
            pygame.draw.circle(surf, (90, 190, 40), (x, y), int(r + 3))
            pygame.draw.circle(surf, (170, 245, 90), (x, y), int(r))
            pygame.draw.circle(surf, (240, 255, 210), (x, y), int(r * 0.45))
        elif self.tipo == "ceniza":
            for i in range(5):
                a = self.t * 14 + i * 1.26
                px = x + math.cos(a) * 6
                py = y + math.sin(a) * 4
                col = (95, 90, 86) if i % 2 else (170, 165, 158)
                pygame.draw.circle(surf, col, (int(px), int(py)), 6 - i % 3)
        else:
            pygame.draw.circle(surf, (70, 60, 52), (x, y), 8)
            pygame.draw.circle(surf, (140, 126, 110), (x - 1, y - 1), 6)


class Bocadillo:
    """Globito de diálogo que sigue a un personaje."""

    def __init__(self, unidad, texto, dur=1.7):
        self.u = unidad
        self.texto = texto
        self.t = self.dur = dur

    def update(self, dt):
        self.t -= dt
        return self.t > 0 and self.u.muriendo is None

    def draw(self, surf, txt):
        s = txt.render(self.texto, 22, (40, 26, 16), borde=None)
        aparece = min(1.0, (self.dur - self.t) / 0.15)
        x = int(self.u.x)
        y = int(self.u.y - self.u.d["alto"] - 52 - (14 if self.u.d["andar"] == "flota" else 0))
        r = s.get_rect(center=(x, y)).inflate(22, 14)
        if aparece < 1:
            r = r.inflate(-int(r.w * (1 - aparece)), -int(r.h * (1 - aparece)))
        r.clamp_ip(pygame.Rect(4, CAMPO_TOP - 20, W - 8, CAMPO_BOT - CAMPO_TOP))
        pygame.draw.polygon(surf, COL["blanco"], [(x - 7, r.bottom - 2), (x + 7, r.bottom - 2), (x, r.bottom + 10)])
        pygame.draw.rect(surf, COL["blanco"], r, border_radius=12)
        pygame.draw.rect(surf, (40, 26, 16), r, 2, border_radius=12)
        if aparece >= 1:
            surf.blit(s, s.get_rect(center=r.center))


class Cuete:
    """Cohete de fiesta: sube silbando y revienta en chispas de colores."""

    COLORES = [(255, 90, 90), (255, 220, 80), (110, 200, 255), (150, 255, 140), (255, 140, 230), (255, 255, 255)]

    def __init__(self, x, y_final):
        self.x, self.y = x, H - 100
        self.y_final = y_final
        self.color = random.choice(self.COLORES)

    def update(self, dt, juego):
        self.y -= 620 * dt
        juego.particulas.append(Particula(self.x + random.uniform(-2, 2), self.y + 8, (255, 210, 140),
                                          vx=random.uniform(-10, 10), vy=40, vida=0.25, tam=3, gravedad=0))
        if self.y <= self.y_final:
            for i in range(36):
                a = i / 36 * math.tau
                v = random.uniform(150, 260)
                juego.particulas.append(Particula(self.x, self.y, self.color, vx=math.cos(a) * v,
                                                  vy=math.sin(a) * v, vida=random.uniform(0.6, 1.0), tam=4,
                                                  gravedad=120))
            juego.sonar("cuete", 0.5)
            return False
        return True

    def draw(self, surf):
        pygame.draw.circle(surf, self.color, (int(self.x), int(self.y)), 4)


# ── Torres (casitas de adobe) ────────────────────────────────────────────────
class Torre:
    RADIO = 58
    ALCANCE = 240        # las casas tiran piedras a lo que se acerca
    DANO = 60
    CADENCIA = 1.0

    def __init__(self, equipo):
        self.equipo = equipo
        self.x = W // 2
        self.y = CAMPO_BOT - 26 if equipo == 0 else CAMPO_TOP + 172     # base de la casa
        self.vida = self.max = TORRE_VIDA
        self.temblor = 0.0
        self.cd = 0.0

    @property
    def viva(self):
        return self.vida > 0

    def punto_golpe(self):
        return self.x, self.y - 50

    def recibir(self, dano, juego):
        if not self.viva:
            return
        if self.equipo == 1:
            juego.estad["dano_casa"] += min(dano, self.vida)
        self.vida = max(0, self.vida - dano)
        self.temblor = 0.2
        juego.sacudir(4, 0.15)
        px, py = self.punto_golpe()
        juego.particulas += chispas(px, py, (190, 120, 80), 6)
        juego.textos.append(TextoFlotante(px, py - 30, str(dano), (255, 230, 120)))
        if not self.viva:
            juego.sonar("casa_cae")
            juego.sacudir(14, 0.7)
            juego.destello = 0.35
            juego.particulas += humo(self.x, self.y - 40, 24, (90, 80, 76))
            juego.particulas += chispas(self.x, self.y - 50, (200, 120, 70), 30, 1.5)

    def update(self, dt, juego=None):
        self.temblor = max(0, self.temblor - dt)
        if juego is None or not self.viva or juego.estado != "jugando":
            return
        self.cd = max(0.0, self.cd - dt)
        if self.cd > 0:
            return
        cerca = [u for u in juego.unidades if u.equipo != self.equipo and u.viva and u.aparece <= 0
                 and math.hypot(u.x - self.x, u.y - self.y) <= self.ALCANCE]
        if cerca:
            obj = min(cerca, key=lambda u: math.hypot(u.x - self.x, u.y - self.y))
            juego.proyectiles.append(Proyectil(self.x, self.y - 100, obj, self.DANO, "piedra", self.equipo))
            self.cd = self.CADENCIA

    def draw(self, surf, txt):
        x = self.x + (random.uniform(-3, 3) if self.temblor else 0)
        y = self.y
        col = COLOR_EQUIPO[self.equipo]
        pygame.draw.ellipse(surf, (50, 80, 40), (x - 70, y - 10, 140, 22))
        if not self.viva:
            for dx, dy, w, h in ((-50, -24, 40, 24), (-10, -30, 46, 30), (24, -20, 34, 20)):
                pygame.draw.rect(surf, (150, 128, 104), (x + dx, y + dy, w, h), border_radius=5)
            pygame.draw.polygon(surf, (150, 70, 48), [(x - 30, y - 30), (x + 10, y - 44), (x + 40, y - 22)])
            return
        # Paredes de adobe
        pygame.draw.rect(surf, (232, 212, 172), (x - 56, y - 78, 112, 80))
        pygame.draw.rect(surf, (176, 150, 112), (x - 56, y - 78, 112, 80), 3)
        pygame.draw.rect(surf, col, (x - 56, y - 16, 112, 16))           # franja de color
        # Puerta y ventana
        pygame.draw.rect(surf, (110, 70, 40), (x - 14, y - 50, 28, 50), border_top_left_radius=12,
                         border_top_right_radius=12)
        pygame.draw.rect(surf, (80, 120, 160), (x + 24, y - 62, 22, 20))
        pygame.draw.rect(surf, (110, 70, 40), (x + 24, y - 62, 22, 20), 3)
        # Techo de teja
        techo = [(x - 70, y - 76), (x + 70, y - 76), (x + 44, y - 116), (x - 44, y - 116)]
        pygame.draw.polygon(surf, (184, 82, 52), techo)
        for i in range(-60, 61, 14):
            pygame.draw.line(surf, (150, 62, 40), (x + i, y - 77), (x + i * 0.63, y - 115), 2)
        pygame.draw.polygon(surf, (120, 50, 32), techo, 3)
        # Banderita
        asta = x + (-40 if self.equipo == 0 else 40)
        pygame.draw.line(surf, (60, 40, 30), (asta, y - 114), (asta, y - 160), 3)
        sentido = 1 if self.equipo == 0 else -1
        pygame.draw.polygon(surf, col, [(asta, y - 160), (asta + 30 * sentido, y - 152), (asta, y - 144)])
        # Vida (la tuya arriba del techo, la del rival debajo de su casa)
        by = y - 182 if self.equipo == 0 else y + 22
        barra(surf, x - 60, by, 120, 12, self.vida / self.max, col)
        txt.dibujar(surf, f"{self.vida}", 22, COL["blanco"], (x - 78, by + 6), "midright")


# ── Unidades ─────────────────────────────────────────────────────────────────
class Unidad:
    APARECE = 0.35
    MUERE = 0.6
    GOLPE = 0.18
    ATERRIZA = 0.2

    def __init__(self, clave, equipo, x, y, nivel=1, potencia=1.0):
        d = PERSONAJES[clave]
        self.clave, self.d, self.equipo = clave, d, equipo
        self.x, self.y = float(x), float(y)
        self.nivel = nivel
        mult = progreso.multiplicador(nivel)
        self.vida = self.max = round(d["vida"] * mult)
        self.fuerza = mult * potencia
        self.dir = 1 if equipo == 0 else -1        # hacia dónde mira (para voltear el dibujo)
        self.adelante = -1 if equipo == 0 else 1   # vos atacás hacia arriba, el rival hacia abajo
        self.cd = 0.3
        self.anim = random.uniform(0, 6)
        self.flash = self.lento = self.ciego = 0.0
        self.golpe = self.aterriza = 0.0
        self.aparece = self.APARECE
        self.muriendo = None
        self.caminando = False
        self.ataque = None            # segundos dentro de la animación de ataque
        self.obj_ataque = None
        self.golpes_hechos = 0

    @property
    def viva(self):
        return self.muriendo is None and self.vida > 0

    def punto_golpe(self):
        return self.x, self.y - self.d["alto"] * 0.5

    def punto_mano(self):
        return self.x + self.dir * self.d["alto"] * 0.15, self.y - self.d["alto"] * 0.65 + self.adelante * 10

    def buscar(self, juego):
        mejor, mejor_d = None, VISION
        for o in juego.unidades:
            if o.equipo != self.equipo and o.viva and o.aparece <= 0:
                dist = math.hypot(o.x - self.x, o.y - self.y)
                if dist < mejor_d:
                    mejor, mejor_d = o, dist
        return mejor or juego.torres[1 - self.equipo]

    @staticmethod
    def distancia(a, obj):
        if isinstance(obj, Unidad):
            return math.hypot(obj.x - a.x, obj.y - a.y) - 34
        return math.hypot(obj.x - a.x, obj.y - 20 - a.y) - Torre.RADIO

    def recibir(self, dano, juego):
        if not self.viva:
            return
        self.vida -= dano
        self.flash = 0.08
        self.golpe = self.GOLPE
        px, py = self.punto_golpe()
        juego.textos.append(TextoFlotante(px + random.uniform(-10, 10), py - 30, str(dano), (255, 255, 255), 26))
        if self.vida <= 0:
            self.muriendo = self.MUERE
            self.ataque = None
            juego.particulas += chispas(px, py, self.d["color"], 18, 1.3)
            juego.particulas += humo(self.x, self.y - 20, 8)
            juego.sonar("muere", 0.7)
            if self.equipo == 1:
                juego.estad["derribados"] += 1
        else:
            juego.sonar("golpe", 0.35)

    # Ataque ──────────────────────────────────────────────────────────────
    def empezar_ataque(self, obj, juego):
        self.ataque = 0.0
        self.obj_ataque = obj
        self.golpes_hechos = 0
        if self.clave == "cadejo" and random.random() < 0.35:
            juego.sonar("grunido", 0.5)

    def golpear(self, juego, n):
        obj = self.obj_ataque
        if obj is None or not obj.viva:
            return
        d = self.d
        dano = round(d["dano"] * self.fuerza / len(d["golpes"]))
        tipo = d["ataque"]
        hx, hy = self.punto_mano()
        if tipo in ("fuego", "ceniza"):
            juego.proyectiles.append(Proyectil(hx, hy, obj, dano, tipo, self.equipo))
            juego.sonar(tipo, 0.7)
            if tipo == "ceniza":
                juego.particulas += humo(hx, hy, 3, (170, 165, 158))
            return
        # Cuerpo a cuerpo: si el enemigo se alejó, el golpe cae al aire
        if self.distancia(self, obj) > d["rango"] + 25:
            return
        px, py = obj.punto_golpe()
        if self.ciego > 0 and random.random() < 0.5:
            juego.textos.append(TextoFlotante(px, py - 40, "¡fallé!", (200, 196, 190), 24))
            juego.sonar(tipo, 0.4)
            return
        obj.recibir(dano, juego)
        if tipo == "machete":
            juego.efectos.append(Efecto("machete", px, py, self.dir, (210, 220, 235), 0.28))
            for _ in range(9):   # astillas, como cuando se tala un árbol
                juego.particulas.append(Particula(
                    px, py, random.choice([(160, 110, 60), (214, 172, 110), (120, 80, 44)]),
                    vx=self.dir * random.uniform(40, 220), vy=random.uniform(-260, -60),
                    vida=random.uniform(0.35, 0.6), tam=random.uniform(2.5, 4.5)))
            juego.particulas += chispas(px, py, (255, 255, 230), 4)
            juego.sonar("machete", 0.8)
            juego.sacudir(3, 0.1)
            if self.equipo == 0:
                juego.estad["machetazos"] += 1
        else:
            juego.efectos.append(Efecto("zarpazo", px, py, self.dir, (235, 45, 40), 0.3, espejo=n % 2 == 1))
            juego.particulas += chispas(px, py, (235, 60, 50), 8)
            juego.sonar("zarpazo", 0.8)
            juego.sacudir(4, 0.12)

    # Lógica ──────────────────────────────────────────────────────────────
    def update(self, dt, juego):
        self.anim += dt
        if self.muriendo is not None:
            self.muriendo -= dt
            return self.muriendo > 0
        if self.aparece > 0:
            self.aparece -= dt
            if self.aparece <= 0:
                self.aterriza = self.ATERRIZA
                juego.efectos.append(Efecto("aro", self.x, self.y, color=COLOR_EQUIPO[self.equipo], dur=0.4))
                juego.particulas += humo(self.x, self.y, 6, (190, 160, 120))
                juego.sonar("cae", 0.6)
            return True
        for nombre in ("flash", "golpe", "aterriza", "lento", "ciego", "cd"):
            setattr(self, nombre, max(0.0, getattr(self, nombre) - dt))
        if self.clave == "cadejo" and random.random() < dt * 5:
            juego.particulas += humo(self.x + random.uniform(-25, 25), self.y - 80, 1, (40, 36, 44))

        d = self.d
        if self.ataque is not None:
            dur = d["dur_ataque"] * (1.3 if self.lento else 1.0)
            self.ataque += dt
            k = self.ataque / dur
            while self.golpes_hechos < len(d["golpes"]) and k >= d["golpes"][self.golpes_hechos]:
                self.golpear(juego, self.golpes_hechos)
                self.golpes_hechos += 1
            if d["ataque"] == "fuego" and k < 0.6 and random.random() < 0.7:
                hx, hy = self.punto_mano()
                juego.particulas.append(Particula(hx + random.uniform(-14, 14), hy + random.uniform(-10, 10),
                                                  (130, 230, 60), vx=random.uniform(-15, 15),
                                                  vy=random.uniform(-70, -30), vida=0.4, tam=4, gravedad=0))
            if k >= 1:
                self.ataque = None
            self.caminando = False
        else:
            obj = self.buscar(juego)
            if self.distancia(self, obj) > d["rango"]:
                tx, ty = (obj.x, obj.y) if isinstance(obj, Unidad) else (obj.x, obj.y - 20)
                dx, dy = tx - self.x, ty - self.y
                dist = math.hypot(dx, dy) or 1
                vel = d["vel"] * (0.55 if self.lento else 1.0)
                self.x += dx / dist * vel * dt
                self.y += dy / dist * vel * dt
                self.caminando = True
            else:
                self.caminando = False
                if self.cd <= 0:
                    self.empezar_ataque(obj, juego)
                    self.cd = d["cadencia"] * (1.4 if self.lento else 1.0)

        # No amontonarse con los compañeros
        for o in juego.unidades:
            if o is not self and o.equipo == self.equipo and o.viva:
                ox, oy = self.x - o.x, self.y - o.y
                dd = math.hypot(ox, oy)
                if 0 < dd < 34:
                    empuje = (34 - dd) * 3 * dt
                    self.x += ox / dd * empuje
                    self.y += oy / dd * empuje
        self.x = max(X_MIN, min(X_MAX, self.x))
        self.y = max(Y_MIN, min(Y_MAX, self.y))
        return True

    # Animación ───────────────────────────────────────────────────────────
    def pose(self):
        """Devuelve (inclinación, avance x, altura y, escala x, escala y, elevación)."""
        d, t = self.d, self.anim
        ang = dx = dy = 0.0
        sx = sy = 1.0
        alzar = 0.0
        andar = d["andar"]
        if andar == "flota":                     # la Siguanaba nunca toca el suelo
            alzar = 12 + math.sin(t * 2.2) * 5
            ang += math.sin(t * 1.6) * 4
        if self.caminando:
            if andar == "salta":                 # el Cipitío va dando saltitos
                f = math.sin(t * 10)
                alzar += abs(f) * 11
                ang += f * 9
                c = 1 - abs(f)
                sy *= 1 - 0.1 * c * c
                sx *= 1 + 0.07 * c * c
            elif andar == "pesado":              # Don Lencho camina meciéndose
                f = math.sin(t * 7)
                alzar += abs(f) * 4
                ang += f * 7
            elif andar == "galope":              # el Cadejo galopa agachado
                f = math.sin(t * 8)
                alzar += abs(f) * 7
                ang += 8 + math.sin(t * 16) * 4
                sx *= 1 + 0.05 * math.sin(t * 16)
                sy *= 1 - 0.04 * math.sin(t * 16)
            else:
                ang += 6
        elif self.ataque is None:                # respirando
            sy *= 1 + 0.025 * math.sin(t * 2.4)
            sx *= 1 - 0.012 * math.sin(t * 2.4)
        if self.ataque is not None:
            k = self.ataque / (d["dur_ataque"] * (1.3 if self.lento else 1.0))
            a, ax, ay, asx, asy = interpolar(d["cuadros"], k)
            ang += a
            dx += ax
            dy += ay
            sx *= asx
            sy *= asy
        if self.golpe > 0:                       # retrocede al recibir un golpe
            g = self.golpe / self.GOLPE
            ang -= 12 * g
            dx -= 7 * g
        if self.aterriza > 0:                    # se aplasta al caer
            g = self.aterriza / self.ATERRIZA
            sy *= 1 - 0.18 * g
            sx *= 1 + 0.14 * g
        if self.muriendo is not None:            # se cae de espaldas
            m = 1 - self.muriendo / self.MUERE
            m = m * m * (3 - 2 * m)
            ang -= 85 * m
            dx -= 10 * m
        return ang, dx, dy, sx, sy, alzar

    def draw(self, surf, rec):
        ang, dx, dy, sx, sy, alzar = self.pose()
        caida = 0.0
        if self.aparece > 0:
            k = self.aparece / self.APARECE
            caida = -k * k * 180
        fx = self.x + dx * self.dir * 0.2
        fy = self.y + dy - alzar + caida + dx * self.adelante

        # Sombra (más chica cuanto más alto va)
        sombra = rec.sombras[self.clave]
        enc = max(0.45, 1 - (alzar - dy) / 70)
        if enc < 0.98:
            sombra = pygame.transform.scale(sombra, (max(1, int(sombra.get_width() * enc)), sombra.get_height()))
        surf.blit(sombra, sombra.get_rect(center=(int(fx), int(self.y + dx * self.adelante))))
        if self.muriendo is None and self.aparece <= 0:
            sw = rec.sombras[self.clave].get_width()
            pygame.draw.ellipse(surf, COLOR_EQUIPO[self.equipo], (self.x - sw / 2, self.y - 8, sw, 16), 3)

        img, off = rec.pose(self.clave, self.equipo, ang, sx, sy, self.flash > 0)
        if self.muriendo is not None:
            m = self.muriendo / self.MUERE
            img = img.copy()
            img.set_alpha(int(255 * min(1.0, m * 1.8)))
        surf.blit(img, img.get_rect(center=(int(fx - off[0]), int(fy - off[1]))))

        if self.muriendo is None and self.aparece <= 0:
            tope = self.y - self.d["alto"] - 16 - (14 if self.d["andar"] == "flota" else 0)
            if self.lento > 0:
                for i in range(3):
                    a = self.anim * 6 + i * 2.09
                    pygame.draw.circle(surf, COL["lento"], (int(self.x + math.cos(a) * 18), int(tope + 2 + math.sin(a) * 5)), 4)
            if self.ciego > 0:                   # nube de ceniza en la cara
                for i in range(4):
                    a = self.anim * 4 + i * 1.57
                    col = (120, 116, 110) if i % 2 else (175, 170, 164)
                    pygame.draw.circle(surf, col, (int(self.x + math.cos(a) * 14), int(tope + 16 + math.sin(a) * 4)), 6)
            bw = 54 if self.d["alto"] < 90 else 66
            barra(surf, self.x - bw / 2, tope - 8, bw, 7, max(0, self.vida / self.max), COLOR_EQUIPO[self.equipo])
            ix = int(self.x - bw / 2 - 9)
            pygame.draw.circle(surf, (30, 22, 18), (ix, int(tope - 5)), 9)
            pygame.draw.circle(surf, COLOR_EQUIPO[self.equipo], (ix, int(tope - 5)), 9, 2)
            juego_txt = rec.txt.render(str(self.nivel), 18, COL["blanco"], borde=None)
            surf.blit(juego_txt, juego_txt.get_rect(center=(ix, int(tope - 4))))


# ── Oponente (CPU) ───────────────────────────────────────────────────────────
class CPU:
    def __init__(self, rng):
        self.rng = rng
        self.espera = 4.0
        self.siguiente = rng.choice([k for k in ORDEN if progreso.DESBLOQUEO_PERSONAJES[k] == 0])

    def update(self, dt, juego):
        self.espera -= dt
        if self.espera > 0:
            return
        if juego.horchata[1] < PERSONAJES[self.siguiente]["costo"]:
            return
        amenazas = [u for u in juego.unidades if u.equipo == 0 and u.viva and u.y < y_avance(0.42)]
        if amenazas:
            objetivo = min(amenazas, key=lambda u: u.y)       # el que más se acercó a su casa
            y = self.rng.uniform(y_avance(0.74), y_avance(0.62))
            x = max(X_MIN, min(X_MAX, objetivo.x + self.rng.uniform(-40, 40)))
        else:
            y = self.rng.uniform(max(Y_MIN + 10, y_avance(0.86)), y_avance(0.68))
            x = self.rng.uniform(X_MIN + 40, X_MAX - 40)
        juego.desplegar(self.siguiente, 1, x, y)
        # Para que sea parejo, la CPU solo usa los personajes que el jugador ya desbloqueó
        self.siguiente = self.rng.choice([k for k in ORDEN if juego.prog.personaje_abierto(k)])
        self.espera = self.rng.uniform(1.5, 3.5)


# ── Juego ────────────────────────────────────────────────────────────────────
class Juego:
    """Estados: menu, personajes, misiones, cantaros, abriendo, jugando, fin."""

    BOTON_SONIDO = (W - 36, 30)

    def __init__(self, recursos, semilla=None, prog=None):
        self.rec = recursos
        self.rng = random.Random(semilla)
        if semilla is not None:
            random.seed(semilla)
        self.prog = prog or progreso.Progreso.cargar()
        self.estado = "menu"
        self.anim = 0.0
        self.aviso = None
        self.temblor = 0.0
        self.fuerza_temblor = 0.0
        self.destello = 0.0
        self.cuetes = []
        self.t_cuete = 0.0
        self.abrir = None
        abiertas = [i for i, e in enumerate(ESCENARIOS) if self.prog.arena_abierta(e[0])]
        self.escenario = abiertas[-1] if abiertas else 0
        self.reiniciar()

    def sonar(self, nombre, vol=1.0):
        self.rec.snd(nombre, vol)

    def sacudir(self, fuerza, dur):
        if fuerza >= self.fuerza_temblor or self.temblor <= 0:
            self.fuerza_temblor = fuerza
        self.temblor = max(self.temblor, dur)

    def avisar(self, texto, dur=1.6):
        self.aviso = (texto, dur)

    def reiniciar(self):
        self.unidades, self.proyectiles = [], []
        self.particulas, self.efectos, self.textos = [], [], []
        self.bocadillos = []
        self.torres = [Torre(0), Torre(1)]
        self.horchata = [HORCHATA_INICIAL, HORCHATA_INICIAL]
        self.seleccion = None
        self.tiempo = float(DURACION)
        self.ganador = None
        self.ganador_pendiente = None
        self.final_lento = 0.0
        self.t_fin = 0.0
        self.cpu = CPU(self.rng)
        self.estad = {k: 0 for k in ("machetazos", "cegados", "frenados", "dano_casa", "derribados",
                                     "jugadas_cipitio", "jugadas_lencho", "jugadas_siguanaba", "jugadas_cadejo")}
        self.resumen = None
        self.evento = progreso.evento_activo()
        self.nivel_cpu = progreso.nivel_cpu(self.prog.copas, self.prog.nivel_promedio())
        self.frase_final = ""

    # Entrada ───────────────────────────────────────────────────────────────
    def click(self, pos):
        if math.hypot(pos[0] - self.BOTON_SONIDO[0], pos[1] - self.BOTON_SONIDO[1]) < 24:
            self.rec.snd.alternar()
            return
        self.rec.snd.tocar_musica()
        manejar = getattr(self, f"click_{self.estado}")
        manejar(pos)

    def click_menu(self, pos):
        for i, (clave, lugar, _) in enumerate(ESCENARIOS):
            if rect_arena(i).collidepoint(pos):
                if self.prog.arena_abierta(clave):
                    self.escenario = i
                    self.sonar("carta", 0.5)
                else:
                    self.avisar(f"{lugar} se abre con {progreso.ARENAS[clave]} copas")
                    self.sonar("sin_horchata", 0.5)
                return
        if BTN_PELEAR.collidepoint(pos):
            self.empezar(self.escenario)
        elif BTN_PERSONAJES.collidepoint(pos):
            self.ir("personajes")
        elif BTN_MISIONES.collidepoint(pos):
            self.prog.misiones_de_hoy()
            self.ir("misiones")
        elif BTN_CANTAROS.collidepoint(pos):
            self.ir("cantaros")

    def ir(self, estado):
        self.estado = estado
        self.cuetes = []
        self.particulas = []
        self.sonar("carta", 0.5)

    def click_personajes(self, pos):
        if BTN_VOLVER.collidepoint(pos):
            return self.ir("menu")
        for i, clave in enumerate(ORDEN):
            if rect_mejorar(i).collidepoint(pos):
                if self.prog.mejorar(clave):
                    self.sonar("premio")
                    r = rect_ficha(i)
                    self.particulas += chispas(r.centerx, r.y + 120, COL["dorado"], 30, 1.4)
                    self.avisar(f"¡{PERSONAJES[clave]['nombre']} subió a nivel {self.prog.nivel(clave)}!")
                elif not self.prog.personaje_abierto(clave):
                    self.avisar(f"Se abre con {progreso.DESBLOQUEO_PERSONAJES[clave]} copas")
                elif self.prog.costo_mejora(clave):
                    cartas, monedas = self.prog.costo_mejora(clave)
                    if self.prog.cartas(clave) < cartas:
                        self.avisar("Te faltan cartas: sacalas de los cántaros")
                    else:
                        self.avisar("Te faltan monedas")
                    self.sonar("sin_horchata", 0.5)

    def click_misiones(self, pos):
        if BTN_VOLVER.collidepoint(pos):
            return self.ir("menu")
        for i in range(4):
            if rect_cobrar(i).collidepoint(pos):
                r = self.prog.cobrar_mision(i)
                if r is None:
                    return
                if r[0] == "monedas":
                    self.sonar("premio")
                    self.avisar(f"+{r[1]} monedas")
                elif r[0] == "cantaro":
                    self.sonar("premio")
                    self.avisar(f"¡Ganaste un {progreso.CANTAROS[r[1]]['nombre']}!")
                else:
                    self.avisar("Tus cántaros están llenos: abrí alguno primero")
                b = rect_cobrar(i)
                self.particulas += chispas(b.centerx, b.centery, COL["dorado"], 20)

    def click_cantaros(self, pos):
        if BTN_VOLVER.collidepoint(pos):
            return self.ir("menu")
        for i in range(len(self.prog.d["cantaros"])):
            if rect_abrir(i).collidepoint(pos) or rect_slot(i).collidepoint(pos):
                return self.empezar_apertura(i, "cantaros")

    def empezar_apertura(self, i, volver):
        tipo = self.prog.d["cantaros"][i]
        premios = self.prog.abrir_cantaro(i)
        self.abrir = {"tipo": tipo, "premios": premios, "fase": "sacudir", "t": 0.0, "i": 0, "volver": volver}
        self.particulas = []
        self.estado = "abriendo"

    def click_abriendo(self, pos):
        a = self.abrir
        if a["fase"] == "sacudir":
            a["t"] = max(a["t"], 0.85)          # tocar apura la apertura
        elif a["fase"] == "premio":
            a["i"] += 1
            a["t"] = 0.0
            if a["i"] >= len(a["premios"]):
                a["fase"] = "resumen"
            else:
                self.sonar("premio", 0.7)
        elif a["fase"] == "resumen":
            self.estado = a["volver"]
            self.abrir = None
            self.particulas = []

    def click_jugando(self, pos):
        if self.final_lento > 0:
            return
        for i in range(len(ORDEN)):
            if rect_carta(i).collidepoint(pos):
                self.elegir(i)
                return
        if self.seleccion is not None:
            x, y = pos
            if zona_valida(0, x, y):
                if self.desplegar(ORDEN[self.seleccion], 0, x, y):
                    self.seleccion = None
            elif CAMPO_TOP <= y <= CAMPO_BOT:
                self.avisar("Solo podés jugar en tu lado del campo", 1.5)

    def click_fin(self, pos):
        if self.t_fin < 0.8:
            return
        r = self.resumen or {}
        if r.get("cantaro") and BTN_FIN_ABRIR.collidepoint(pos) and self.prog.d["cantaros"]:
            self.resumen["cantaro"] = None
            return self.empezar_apertura(len(self.prog.d["cantaros"]) - 1, "menu")
        if BTN_FIN_SEGUIR.collidepoint(pos) or not r.get("cantaro"):
            self.estado = "menu"
            self.cuetes = []
            self.particulas = []
            abiertas = [i for i, e in enumerate(ESCENARIOS) if self.prog.arena_abierta(e[0])]
            if r.get("arenas"):
                self.escenario = abiertas[-1]

    def empezar(self, escenario):
        clave, lugar, _ = ESCENARIOS[escenario]
        if not self.prog.arena_abierta(clave):
            self.avisar(f"{lugar} se abre con {progreso.ARENAS[clave]} copas")
            return
        self.escenario = escenario
        self.reiniciar()
        self.estado = "jugando"
        self.sonar("carta", 0.7)

    def elegir(self, i):
        clave = ORDEN[i]
        if not self.prog.personaje_abierto(clave):
            self.avisar(f"{PERSONAJES[clave]['nombre']} se abre con {progreso.DESBLOQUEO_PERSONAJES[clave]} copas")
            self.sonar("sin_horchata", 0.6)
        elif self.seleccion == i:
            self.seleccion = None
        elif self.horchata[0] >= PERSONAJES[clave]["costo"]:
            self.seleccion = i
            self.sonar("carta", 0.6)
        else:
            self.avisar("Te falta fresco de horchata", 1.2)
            self.sonar("sin_horchata", 0.6)

    def tecla(self, key):
        if key == pygame.K_m:
            self.rec.snd.alternar()
        elif key == pygame.K_ESCAPE:
            if self.estado == "jugando":
                self.seleccion = None
            elif self.estado in ("personajes", "misiones", "cantaros"):
                self.estado = "menu"
        elif self.estado == "jugando":
            if key == pygame.K_r:
                self.empezar(self.escenario)
            elif pygame.K_1 <= key <= pygame.K_4:
                self.elegir(key - pygame.K_1)
        elif self.estado == "menu" and key in (pygame.K_SPACE, pygame.K_RETURN):
            self.empezar(self.escenario)
        elif self.estado in ("fin", "abriendo") and key in (pygame.K_SPACE, pygame.K_RETURN):
            self.click(BTN_FIN_SEGUIR.center if self.estado == "fin" else (0, 0))

    def potencia(self, clave):
        if self.evento and "potencia" in self.evento:
            return self.evento["potencia"].get(clave, 1.0)
        return 1.0

    def desplegar(self, clave, equipo, x, y):
        costo = PERSONAJES[clave]["costo"]
        if self.horchata[equipo] < costo or not zona_valida(equipo, x, y):
            return False
        if equipo == 0 and not self.prog.personaje_abierto(clave):
            return False
        self.horchata[equipo] -= costo
        nivel = self.prog.nivel(clave) if equipo == 0 else self.nivel_cpu
        u = Unidad(clave, equipo, x, y, nivel, self.potencia(clave))
        self.unidades.append(u)
        self.sonar(PERSONAJES[clave]["voz"], 0.8 if equipo == 0 else 0.55)
        if equipo == 0:
            self.estad[f"jugadas_{clave}"] += 1
        if len(self.bocadillos) < 3 and random.random() < 0.7:
            self.bocadillos.append(Bocadillo(u, random.choice(FRASES[clave])))
        return True

    # Lógica ────────────────────────────────────────────────────────────────
    def update(self, dt):
        self.anim += dt
        self.temblor = max(0.0, self.temblor - dt)
        self.destello = max(0.0, self.destello - dt)
        if self.aviso:
            texto, t = self.aviso
            self.aviso = (texto, t - dt) if t - dt > 0 else None
        self.particulas = [p for p in self.particulas if p.update(dt)]
        self.cuetes = [c for c in self.cuetes if c.update(dt, self)]

        if self.estado == "abriendo":
            self.update_apertura(dt)
            return
        if self.estado == "menu" and self.evento and self.evento.get("cuetes"):
            self.lanzar_cuetes(dt, 2.5)
        if self.estado not in ("jugando", "fin"):
            return

        self.efectos = [e for e in self.efectos if e.update(dt)]
        self.textos = [t for t in self.textos if t.update(dt)]
        self.bocadillos = [b for b in self.bocadillos if b.update(dt)]
        if self.estado == "fin":
            self.t_fin += dt
            for t in self.torres:
                t.update(dt, self)
            if self.ganador == 0 and self.evento and self.evento.get("cuetes"):
                self.lanzar_cuetes(dt, 0.45)
            return

        # Cámara lenta en el golpe final
        if self.final_lento > 0:
            self.final_lento -= dt
            dt *= 0.25
            if self.final_lento <= 0:
                self.terminar(self.ganador_pendiente)
                return

        for t in self.torres:
            t.update(dt, self)
        self.tiempo -= dt
        for i in (0, 1):
            self.horchata[i] = min(HORCHATA_MAX, self.horchata[i] + HORCHATA_POR_SEG * dt)
        if self.seleccion is not None and self.horchata[0] < PERSONAJES[ORDEN[self.seleccion]]["costo"]:
            self.seleccion = None
        if self.final_lento <= 0:
            self.cpu.update(dt, self)
        self.unidades = [u for u in self.unidades if u.update(dt, self)]
        self.proyectiles = [p for p in self.proyectiles if p.update(dt, self)]

        if self.final_lento > 0:
            return
        caidas = [not t.viva for t in self.torres]
        if any(caidas):
            self.ganador_pendiente = None if all(caidas) else (1 if caidas[0] else 0)
            self.final_lento = 1.4
            self.seleccion = None
        elif self.tiempo <= 0:
            self.tiempo = 0
            a, b = self.torres[0].vida, self.torres[1].vida
            self.terminar(None if a == b else (0 if a > b else 1))

    def lanzar_cuetes(self, dt, cada):
        self.t_cuete -= dt
        if self.t_cuete <= 0:
            self.t_cuete = random.uniform(cada * 0.6, cada * 1.3)
            self.cuetes.append(Cuete(random.uniform(80, W - 80), random.uniform(160, 420)))

    def terminar(self, ganador):
        for u in self.unidades:          # que nadie quede congelado cayendo del cielo
            u.aparece = 0
        self.estado = "fin"
        self.ganador = ganador
        self.seleccion = None
        self.t_fin = 0.0
        self.resumen = self.prog.registrar_partida(ganador, self.estad)
        if ganador == 0:
            self.sonar("victoria")
            self.frase_final = random.choice(FRASES_GANAR)
        elif ganador == 1:
            self.sonar("derrota")
            self.frase_final = random.choice(FRASES_PERDER)
        else:
            self.frase_final = "¡Parejos!"

    def update_apertura(self, dt):
        a = self.abrir
        a["t"] += dt
        if a["fase"] == "sacudir" and a["t"] >= 1.0:
            a["fase"] = "premio"
            a["t"] = 0.0
            self.sonar("romper")
            base, franja, _ = COLORES_CANTARO[a["tipo"]]
            for _ in range(26):
                self.particulas.append(Particula(W // 2, H // 2 - 20, random.choice([base, franja]),
                                                 vx=random.uniform(-380, 380), vy=random.uniform(-420, -60),
                                                 vida=random.uniform(0.6, 1.1), tam=random.uniform(5, 10), gravedad=700))
            self.particulas += chispas(W // 2, H // 2 - 20, COL["dorado"], 30, 1.6)
            self.sonar("premio", 0.7)

    # Dibujo ────────────────────────────────────────────────────────────────
    def draw(self, surf, mouse=(0, 0)):
        rec, txt = self.rec, self.rec.txt
        surf.blit(rec.fondos[ESCENARIOS[self.escenario][0]], (0, 0))
        if self.estado in ("menu", "personajes", "misiones", "cantaros", "abriendo"):
            surf.blit(rec.velo, (0, 0))
            if self.estado == "menu":                 # cuetes detrás del menú
                for c in self.cuetes:
                    c.draw(surf)
                for p in self.particulas:
                    p.draw(surf)
            getattr(self, f"draw_{self.estado}")(surf, mouse)
            if self.estado != "menu":
                for p in self.particulas:
                    p.draw(surf)
            if self.aviso:
                txt.dibujar(surf, self.aviso[0], 30, (255, 210, 130), (W // 2, 862 if self.estado == "menu" else 1170))
            return

        if self.evento and self.evento.get("noche"):
            surf.blit(rec.noche, (0, CAMPO_TOP))
        if self.seleccion is not None:
            surf.blit(rec.zona_ok, (0, CENTRO_Y))
            surf.blit(rec.zona_no, (0, CAMPO_TOP))

        cosas = self.torres + self.unidades
        cosas.sort(key=lambda c: c.y)
        for c in cosas:
            if isinstance(c, Torre):
                c.draw(surf, txt)
            else:
                c.draw(surf, rec)
        for p in self.proyectiles:
            p.draw(surf)
        for e in self.efectos:
            e.draw(surf)
        for p in self.particulas:
            p.draw(surf)
        for t in self.textos:
            t.draw(surf, txt)
        for b in self.bocadillos:
            b.draw(surf, txt)

        if self.seleccion is not None and zona_valida(0, *mouse):
            fantasma = rec.fantasmas[ORDEN[self.seleccion]]
            surf.blit(fantasma, fantasma.get_rect(midbottom=mouse))

        self.draw_hud(surf)
        self.draw_panel(surf, mouse)

        if not self.unidades and self.seleccion is None and self.estado == "jugando" and self.tiempo > DURACION - 12:
            txt.dibujar(surf, "Elegí una carta y tocá", 32, COL["blanco"], (W // 2, CENTRO_Y + 50))
            txt.dibujar(surf, "tu lado del campo (abajo)", 32, COL["blanco"], (W // 2, CENTRO_Y + 88))
        if self.aviso:
            txt.dibujar(surf, self.aviso[0], 30, (255, 200, 120), (W // 2, CENTRO_Y))
        if self.final_lento > 0:
            txt.dibujar(surf, "¡SE CAYÓ", 90, COL["dorado"], (W // 2, CENTRO_Y - 50), grosor=4)
            txt.dibujar(surf, "LA CASA!", 90, COL["dorado"], (W // 2, CENTRO_Y + 40), grosor=4)

        if self.temblor > 0:
            f = self.fuerza_temblor * min(1.0, self.temblor / 0.15)
            dx, dy = int(random.uniform(-f, f)), int(random.uniform(-f, f))
            copia = surf.copy()
            surf.fill(COL["hud"])
            surf.blit(copia, (dx, dy))
        if self.destello > 0:
            rec.blanco.set_alpha(int(200 * self.destello / 0.35))
            surf.blit(rec.blanco, (0, 0))

        if self.estado == "fin":
            self.draw_fin(surf, mouse)
            for c in self.cuetes:
                c.draw(surf)

    def draw_barra_menu(self, surf, titulo):
        txt = self.rec.txt
        pygame.draw.rect(surf, (16, 12, 10), (0, 0, W, 92))
        pygame.draw.line(surf, COL["dorado"], (0, 92), (W, 92), 2)
        txt.dibujar(surf, titulo, 40, COL["dorado"], (20, 30), "midleft")
        d = self.prog.d
        txt.dibujar(surf, f"Récord {d['record_copas']}  ·  Racha {d['mejor_racha']}  ·  Victorias {d['victorias']}",
                    20, COL["gris"], (20, 68), "midleft", borde=None)
        dibujar_copa(surf, W - 248, 66, 28)
        txt.dibujar(surf, str(self.prog.copas), 32, COL["blanco"], (W - 226, 68), "midleft")
        dibujar_moneda(surf, W - 126, 68, 28)
        txt.dibujar(surf, str(self.prog.monedas), 32, COL["blanco"], (W - 104, 68), "midleft")
        dibujar_bocina(surf, *self.BOTON_SONIDO, self.rec.snd.mudo)

    CONSEJOS = ["La Siguanaba frena a los enemigos con su fuego verde",
                "Al que el Cipitío ciega con ceniza falla la mitad de sus golpes",
                "Las casas tiran piedras: no mandés a un personaje solo",
                "Con las cartas de los cántaros subís de nivel a tus personajes",
                "El Cadejo Negro aguanta mucho: ponelo adelante de los demás",
                "Completá las 3 misiones del día y ganás un cántaro pintado"]

    def draw_menu(self, surf, mouse):
        rec, txt = self.rec, self.rec.txt
        self.draw_barra_menu(surf, "JUEGO DE CARTAS")
        # Evento
        if self.evento:
            r = pygame.Rect(20, 104, W - 40, 42)
            pygame.draw.rect(surf, (120, 30, 40), r, border_radius=21)
            pygame.draw.rect(surf, COL["dorado"], r, 2, border_radius=21)
            txt.dibujar(surf, f"{self.evento['nombre']}: {self.evento['texto']}", 22, COL["dorado"], r.center, borde=None)
        else:
            ev, dias = progreso.proximo_evento()
            txt.dibujar(surf, f"Próximo evento: {ev['nombre']} (en {dias} días)", 22, COL["gris"], (W // 2, 125), borde=None)
        # Personajes
        for i, clave in enumerate(ORDEN):
            d = PERSONAJES[clave]
            cx = 90 + i * 180
            abierto = self.prog.personaje_abierto(clave)
            img = rec.chicos[clave] if abierto else rec.siluetas_chicas[clave]
            salto = math.sin(self.anim * 2 + i) * 4 if abierto else 0
            surf.blit(img, img.get_rect(midbottom=(cx, 306 + salto)))
            nombre = d["nombre"].replace("El ", "").replace("La ", "")
            if abierto:
                txt.dibujar(surf, nombre, 26, COL["blanco"], (cx, 328))
                txt.dibujar(surf, f"Nivel {self.prog.nivel(clave)}", 20, COL["horchata"], (cx, 354))
            else:
                dibujar_candado(surf, cx, 250, 36)
                txt.dibujar(surf, nombre, 26, COL["gris"], (cx, 328))
                txt.dibujar(surf, f"{progreso.DESBLOQUEO_PERSONAJES[clave]} copas", 20, COL["gris"], (cx, 354))
        # Escenarios
        for i, (clave, lugar, ciudad) in enumerate(ESCENARIOS):
            r = rect_arena(i)
            abierto = self.prog.arena_abierta(clave)
            elegido = i == self.escenario
            pygame.draw.rect(surf, (40, 30, 22), r, border_radius=14)
            mini = rec.miniaturas[clave]
            mini_r = mini.get_rect(midleft=(r.x + 12, r.centery))
            surf.blit(mini, mini_r, pygame.Rect(0, (mini.get_height() - (r.h - 20)) // 2, mini.get_width(), r.h - 20))
            txt.dibujar(surf, lugar, 32, COL["blanco"] if abierto else COL["gris"], (r.x + 134, r.y + 44), "midleft")
            txt.dibujar(surf, ciudad, 24, COL["horchata"], (r.x + 134, r.y + 82), "midleft", borde=None)
            if not abierto:
                dibujar_candado(surf, r.x + 150, r.y + 118, 30)
                dibujar_copa(surf, r.x + 194, r.y + 116, 26)
                txt.dibujar(surf, f"Se abre con {progreso.ARENAS[clave]} copas", 22, COL["blanco"],
                            (r.x + 214, r.y + 118), "midleft", borde=None)
            elif elegido:
                txt.dibujar(surf, "Aquí vas a pelear", 22, COL["dorado"], (r.x + 134, r.y + 118), "midleft", borde=None)
            else:
                txt.dibujar(surf, "Tocá para elegir", 22, COL["gris"], (r.x + 134, r.y + 118), "midleft", borde=None)
            borde = COL["dorado"] if elegido else ((200, 180, 150) if r.collidepoint(mouse) else (90, 70, 50))
            pygame.draw.rect(surf, borde, r, 4 if elegido else 2, border_radius=14)
        # Botones
        dibujar_boton(surf, txt, BTN_PERSONAJES, "Personajes", color=(70, 120, 190), tam=30)
        dibujar_boton(surf, txt, BTN_MISIONES, "Misiones", color=(70, 150, 90), tam=30)
        dibujar_boton(surf, txt, BTN_CANTAROS, "Cántaros", color=(176, 98, 56), tam=30)
        lugar = ESCENARIOS[self.escenario][1]
        dibujar_boton(surf, txt, BTN_PELEAR, "¡A PELEAR!", tam=64, sub=f"en {lugar}")
        for r, n in ((BTN_PERSONAJES, self.prog.mejoras_disponibles()), (BTN_MISIONES, self.prog.misiones_listas()),
                     (BTN_CANTAROS, len(self.prog.d["cantaros"]))):
            if n:
                dibujar_insignia(surf, txt, r.right - 10, r.y + 8, n)
        consejo = self.CONSEJOS[int(self.anim / 6) % len(self.CONSEJOS)]
        txt.dibujar(surf, consejo, 22, COL["gris"], (W // 2, 1226), borde=None)

    def draw_personajes(self, surf, mouse):
        rec, txt = self.rec, self.rec.txt
        self.draw_barra_menu(surf, "Tus personajes")
        for i, clave in enumerate(ORDEN):
            d = PERSONAJES[clave]
            r = rect_ficha(i)
            abierto = self.prog.personaje_abierto(clave)
            pygame.draw.rect(surf, d["fondo"] if abierto else (50, 44, 40), r, border_radius=14)
            pygame.draw.rect(surf, (25, 16, 10), r, 3, border_radius=14)
            img = rec.medianos[clave] if abierto else rec.siluetas[clave]
            surf.blit(img, img.get_rect(midbottom=(r.centerx, r.y + 190)))
            txt.dibujar(surf, d["nombre"], 30, COL["blanco"], (r.centerx, r.y + 214))
            if not abierto:
                dibujar_candado(surf, r.centerx, r.y + 110, 46)
                txt.dibujar(surf, f"Se abre con {progreso.DESBLOQUEO_PERSONAJES[clave]} copas", 24, COL["blanco"],
                            (r.centerx, r.y + 256), borde=None)
                continue
            nivel = self.prog.nivel(clave)
            mult = progreso.multiplicador(nivel)
            txt.dibujar(surf, f"Nivel {nivel}", 28, COL["dorado"], (r.centerx, r.y + 244))
            costo = self.prog.costo_mejora(clave)
            if costo:
                tiene = self.prog.cartas(clave)
                barra(surf, r.x + 24, r.y + 268, r.w - 48, 16, min(1.0, tiene / costo[0]),
                      (90, 200, 90) if tiene >= costo[0] else (90, 150, 220))
                txt.dibujar(surf, f"Cartas: {tiene} / {costo[0]}", 22, COL["blanco"], (r.centerx, r.y + 298), borde=None)
            else:
                txt.dibujar(surf, "Nivel máximo", 22, COL["blanco"], (r.centerx, r.y + 285), borde=None)
            txt.dibujar(surf, f"Vida {round(d['vida'] * mult)}  ·  Daño {round(d['dano'] * mult)}", 22,
                        COL["horchata"], (r.centerx, r.y + 324), borde=None)
            txt.dibujar(surf, d["rol"], 21, COL["gris"], (r.centerx, r.y + 348), borde=None)
            b = rect_mejorar(i)
            if costo:
                dibujar_boton(surf, txt, b, f"Mejorar · {costo[1]}", self.prog.puede_mejorar(clave), tam=26)
                if self.prog.puede_mejorar(clave):
                    dibujar_moneda(surf, b.right - 24, b.centery, 24)
            else:
                dibujar_boton(surf, txt, b, "¡Al máximo!", False, tam=26)
        # Próximamente
        txt.dibujar(surf, "Próximamente:", 26, COL["dorado"], (20, 1014), "midleft")
        x, y = 20, 1034
        for nombre in progreso.PROXIMAMENTE:
            s = txt.render(nombre, 20, COL["blanco"], borde=None)
            chip = pygame.Rect(x, y, s.get_width() + 22, 30)
            if chip.right > W - 20:
                x, y = 20, y + 38
                chip = pygame.Rect(x, y, s.get_width() + 22, 30)
            pygame.draw.rect(surf, (60, 46, 36), chip, border_radius=15)
            surf.blit(s, s.get_rect(center=chip.center))
            x = chip.right + 8
        dibujar_boton(surf, txt, BTN_VOLVER, "Volver", color=(110, 90, 70), tam=30)

    def draw_misiones(self, surf, mouse):
        txt = self.rec.txt
        self.draw_barra_menu(surf, "Misiones de hoy")
        lista = self.prog.misiones_de_hoy()
        for i, m in enumerate(lista):
            r = rect_mision(i)
            pygame.draw.rect(surf, (44, 34, 26), r, border_radius=14)
            pygame.draw.rect(surf, (90, 70, 50), r, 2, border_radius=14)
            txt.dibujar(surf, m["texto"], 27, COL["blanco"], (r.x + 20, r.y + 34), "midleft", borde=None)
            barra(surf, r.x + 20, r.y + 66, 480, 20, m["progreso"] / m["meta"], (90, 200, 90))
            txt.dibujar(surf, f"{m['progreso']} / {m['meta']}", 24, COL["blanco"], (r.x + 516, r.y + 76), "midleft", borde=None)
            dibujar_moneda(surf, r.x + 40, r.bottom - 46, 34)
            txt.dibujar(surf, f"+{m['premio']} monedas", 30, COL["dorado"], (r.x + 66, r.bottom - 44), "midleft", borde=None)
            b = rect_cobrar(i)
            if m["cobrada"]:
                dibujar_boton(surf, txt, b, "Cobrada", False, tam=28)
            else:
                dibujar_boton(surf, txt, b, "Cobrar", m["progreso"] >= m["meta"], tam=30)
        r = rect_mision(3)
        pygame.draw.rect(surf, (60, 40, 30), r, border_radius=14)
        pygame.draw.rect(surf, COL["dorado"], r, 2, border_radius=14)
        dibujar_cantaro(surf, r.x + 60, r.centery, 80, "pintado")
        txt.dibujar(surf, "Completá las 3 misiones", 28, COL["blanco"], (r.x + 120, r.y + 40), "midleft", borde=None)
        txt.dibujar(surf, "y ganá un Cántaro pintado", 28, COL["dorado"], (r.x + 120, r.y + 76), "midleft", borde=None)
        b = rect_cobrar(3)
        if self.prog.d["misiones"]["bono_cobrado"]:
            dibujar_boton(surf, txt, b, "Cobrado", False, tam=28)
        else:
            dibujar_boton(surf, txt, b, "Cobrar", self.prog.bono_listo(), tam=30)
        txt.dibujar(surf, "Mañana salen misiones nuevas", 24, COL["gris"], (W // 2, 1150), borde=None)
        dibujar_boton(surf, txt, BTN_VOLVER, "Volver", color=(110, 90, 70), tam=30)

    def draw_cantaros(self, surf, mouse):
        txt = self.rec.txt
        self.draw_barra_menu(surf, "Tus cántaros")
        lista = self.prog.d["cantaros"]
        for i in range(progreso.MAX_CANTAROS):
            r = rect_slot(i)
            pygame.draw.rect(surf, (44, 34, 26), r, border_radius=16)
            pygame.draw.rect(surf, (90, 70, 50), r, 2, border_radius=16)
            if i < len(lista):
                tipo = lista[i]
                giro = math.sin(self.anim * 3 + i) * 4
                dibujar_cantaro(surf, r.centerx, r.y + 150, 170, tipo, giro)
                txt.dibujar(surf, progreso.CANTAROS[tipo]["nombre"], 28, COL["blanco"], (r.centerx, r.y + 290), borde=None)
                dibujar_boton(surf, txt, rect_abrir(i), "Abrir", tam=34)
            else:
                txt.dibujar(surf, "Vacío", 32, COL["gris"], (r.centerx, r.y + 160), borde=None)
                txt.dibujar(surf, "Ganá partidas", 24, COL["gris"], (r.centerx, r.y + 204), borde=None)
                txt.dibujar(surf, "para conseguir más", 24, COL["gris"], (r.centerx, r.y + 230), borde=None)
        txt.dibujar(surf, "Cada victoria da un cántaro.", 24, COL["gris"], (W // 2, 970), borde=None)
        txt.dibujar(surf, "Cada 4 victorias, uno pintado.", 24, COL["gris"], (W // 2, 1000), borde=None)
        dibujar_boton(surf, txt, BTN_VOLVER, "Volver", color=(110, 90, 70), tam=30)

    def draw_abriendo(self, surf, mouse):
        rec, txt = self.rec, self.rec.txt
        a = self.abrir
        nombre = progreso.CANTAROS[a["tipo"]]["nombre"]
        if a["fase"] == "sacudir":
            k = a["t"] / 1.0
            giro = math.sin(a["t"] * 40) * 14 * k
            dibujar_cantaro(surf, W // 2, H // 2 - 40 + math.sin(a["t"] * 30) * 4 * k, 300, a["tipo"], giro)
            txt.dibujar(surf, nombre, 46, COL["dorado"], (W // 2, 220))
            txt.dibujar(surf, "Tocá para abrirlo", 32, COL["blanco"], (W // 2, H - 160))
        elif a["fase"] == "premio":
            tipo, clave, cant = a["premios"][a["i"]]
            esc = min(1.0, a["t"] / 0.25)
            esc = 1 + 0.25 * math.sin(esc * math.pi) if esc < 1 else 1
            if tipo == "monedas":
                dibujar_moneda(surf, W // 2, H // 2 - 60, int(200 * esc))
                txt.dibujar(surf, f"+{cant} monedas", 60, COL["dorado"], (W // 2, H // 2 + 110), grosor=3)
            else:
                img = rec.grandes[clave]
                img = pygame.transform.smoothscale(img, (int(img.get_width() * 1.4 * esc), int(img.get_height() * 1.4 * esc)))
                surf.blit(img, img.get_rect(midbottom=(W // 2, H // 2 + 60)))
                txt.dibujar(surf, f"+{cant} cartas", 60, COL["dorado"], (W // 2, H // 2 + 120), grosor=3)
                txt.dibujar(surf, f"de {PERSONAJES[clave]['nombre']}", 40, COL["blanco"], (W // 2, H // 2 + 176))
            txt.dibujar(surf, f"{a['i'] + 1} de {len(a['premios'])}", 26, COL["gris"], (W // 2, 220))
            txt.dibujar(surf, "Tocá para seguir", 32, COL["blanco"], (W // 2, H - 160))
        else:
            txt.dibujar(surf, "Esto traía el", 40, COL["blanco"], (W // 2, 220))
            txt.dibujar(surf, nombre.lower(), 46, COL["dorado"], (W // 2, 270))
            for n, (tipo, clave, cant) in enumerate(a["premios"]):
                y = 380 + n * 110
                if tipo == "monedas":
                    dibujar_moneda(surf, 150, y, 64)
                    txt.dibujar(surf, f"{cant} monedas", 40, COL["blanco"], (210, y), "midleft")
                else:
                    ret = rec.retratos[clave]
                    ret = pygame.transform.smoothscale(ret, (int(ret.get_width() * 0.7), int(ret.get_height() * 0.7)))
                    surf.blit(ret, ret.get_rect(center=(150, y)))
                    txt.dibujar(surf, f"{cant} cartas de", 36, COL["blanco"], (210, y - 18), "midleft")
                    txt.dibujar(surf, PERSONAJES[clave]["nombre"], 36, COL["dorado"], (210, y + 20), "midleft")
            txt.dibujar(surf, "Tocá para continuar", 34, COL["dorado"], (W // 2, H - 160))

    def draw_hud(self, surf):
        txt = self.rec.txt
        _, lugar, _ = ESCENARIOS[self.escenario]
        txt.dibujar(surf, lugar, 24, COL["dorado"], (18, 26), "midleft")
        txt.dibujar(surf, f"Rival nivel {self.nivel_cpu}", 22, COL["rival"], (18, 58), "midleft", borde=None)
        dibujar_taza(surf, 186, 56, 18)
        txt.dibujar(surf, f"{int(self.horchata[1])}", 26, COL["blanco"], (204, 58), "midleft")
        mins, segs = divmod(int(math.ceil(self.tiempo)), 60)
        color = (255, 120, 100) if self.tiempo < 30 else COL["blanco"]
        txt.dibujar(surf, f"{mins}:{segs:02d}", 56, color, (W // 2 + 60, 42))
        dibujar_bocina(surf, *self.BOTON_SONIDO, self.rec.snd.mudo)

    def draw_panel(self, surf, mouse):
        rec, txt = self.rec, self.rec.txt
        # Barra de horchata
        y0 = CAMPO_BOT + 14
        dibujar_taza(surf, 40, y0 + 26, 42)
        txt.dibujar(surf, str(int(self.horchata[0])), 40, COL["blanco"], (40, y0 + 30))
        x0, seg_h = 82, 40
        seg_w = (W - 20 - x0 - 9 * 4) // 10
        for i in range(int(HORCHATA_MAX)):
            r = pygame.Rect(x0 + i * (seg_w + 4), y0 + 6, seg_w, seg_h)
            pygame.draw.rect(surf, (28, 20, 16), r, border_radius=6)
            lleno = max(0.0, min(1.0, self.horchata[0] - i))
            if lleno > 0:
                alto = int(seg_h * lleno)
                color = COL["horchata"] if lleno >= 1 else (190, 168, 132)
                pygame.draw.rect(surf, color, (r.x, r.bottom - alto, seg_w, alto), border_radius=6)
            pygame.draw.rect(surf, COL["horchata_osc"], r, 2, border_radius=6)
        # Cartas
        for i, clave in enumerate(ORDEN):
            d = PERSONAJES[clave]
            r = rect_carta(i)
            abierto = self.prog.personaje_abierto(clave)
            elegida = self.seleccion == i
            if elegida:
                r = r.move(0, -16)
            encima = r.collidepoint(mouse)
            puede = abierto and self.horchata[0] >= d["costo"]
            fondo = d["fondo"] if abierto else (50, 44, 40)
            pygame.draw.rect(surf, fondo, r, border_radius=12)
            pygame.draw.rect(surf, tuple(min(255, c + 30) for c in fondo), (r.x + 5, r.y + 5, r.w - 10, r.h - 48),
                             border_radius=10)
            retrato = rec.retratos[clave] if abierto else rec.retratos_gris[clave]
            surf.blit(retrato, retrato.get_rect(midbottom=(r.centerx, r.bottom - 38)))
            pygame.draw.rect(surf, (24, 18, 14), (r.x, r.bottom - 40, r.w, 40), border_bottom_left_radius=12,
                             border_bottom_right_radius=12)
            txt.dibujar(surf, d["nombre"].replace("El ", "").replace("La ", ""), 24, COL["blanco"],
                        (r.centerx, r.bottom - 20), borde=None)
            if not abierto:
                dibujar_candado(surf, r.centerx, r.centery - 24, 44)
                txt.dibujar(surf, f"{progreso.DESBLOQUEO_PERSONAJES[clave]} copas", 24, COL["blanco"], (r.centerx, r.centery + 20))
            elif not puede:
                surf.blit(rec.carta_apagada, r)
                falta = d["costo"] - self.horchata[0]
                txt.dibujar(surf, f"{math.ceil(falta * 2)} s", 34, COL["blanco"], (r.centerx, r.centery - 10))
            borde = COL["dorado"] if elegida else ((230, 230, 230) if encima and puede else (16, 12, 10))
            pygame.draw.rect(surf, borde, r, 4 if elegida else 3, border_radius=12)
            pygame.draw.circle(surf, (40, 28, 20), (r.x + 22, r.y + 24), 21)
            pygame.draw.circle(surf, COL["horchata"] if puede else COL["gris"], (r.x + 22, r.y + 24), 21, 3)
            txt.dibujar(surf, str(d["costo"]), 34, COL["blanco"], (r.x + 22, r.y + 26))
            if abierto:
                txt.dibujar(surf, f"Nv {self.prog.nivel(clave)}", 22, COL["dorado"], (r.right - 24, r.y + 18), borde=None)
        # Ayuda
        if self.seleccion is not None:
            d = PERSONAJES[ORDEN[self.seleccion]]
            mult = progreso.multiplicador(self.prog.nivel(ORDEN[self.seleccion]))
            ayuda = f"{d['nombre']} · Vida {round(d['vida'] * mult)} · Daño {round(d['dano'] * mult)} · tocá el lado verde"
        elif self.evento:
            ayuda = f"{self.evento['nombre']}: {self.evento['texto'].lower()}"
        else:
            ayuda = "Tocá una carta y después tu lado del campo (abajo)"
        txt.dibujar(surf, ayuda, 20, COL["gris"], (W // 2, H - 6), "midbottom", borde=None)

    def draw_fin(self, surf, mouse):
        txt = self.rec.txt
        surf.blit(self.rec.velo, (0, 0))
        if self.ganador == 0:
            titulo, color = "¡GANASTE!", COL["dorado"]
        elif self.ganador == 1:
            titulo, color = "PERDISTE", COL["rival"]
        else:
            titulo, color = "EMPATE", COL["blanco"]
        txt.dibujar(surf, titulo, 110, color, (W // 2, 230), grosor=4)
        txt.dibujar(surf, self.frase_final, 42, COL["blanco"], (W // 2, 312))
        r = self.resumen or {}
        x_ic, x_tx = 90, 130
        y = 410
        signo = "+" if r.get("copas", 0) >= 0 else ""
        dibujar_copa(surf, x_ic, y, 46)
        txt.dibujar(surf, f"{signo}{r.get('copas', 0)} copas", 40, COL["blanco"], (x_tx, y - 12), "midleft")
        txt.dibujar(surf, f"Ahora tenés {self.prog.copas}", 24, COL["gris"], (x_tx, y + 22), "midleft", borde=None)
        y += 90
        dibujar_moneda(surf, x_ic, y, 44)
        txt.dibujar(surf, f"+{r.get('monedas', 0)} monedas", 40, COL["blanco"], (x_tx, y - 12), "midleft")
        if r.get("evento") and r["evento"].get("monedas_x", 1) > 1:
            txt.dibujar(surf, "¡Dobles por el evento!", 24, COL["dorado"], (x_tx, y + 22), "midleft", borde=None)
        y += 90
        if r.get("cantaro"):
            dibujar_cantaro(surf, x_ic, y, 60, r["cantaro"], math.sin(self.anim * 4) * 6)
            txt.dibujar(surf, "¡Ganaste un", 34, COL["dorado"], (x_tx, y - 16), "midleft")
            txt.dibujar(surf, f"{progreso.CANTAROS[r['cantaro']]['nombre']}!", 34, COL["dorado"], (x_tx, y + 20), "midleft")
            y += 100
        elif r.get("cantaro_lleno"):
            txt.dibujar(surf, "Tus cántaros están llenos:", 28, COL["gris"], (W // 2, y - 14))
            txt.dibujar(surf, "abrí alguno para ganar más", 28, COL["gris"], (W // 2, y + 18))
            y += 80
        for clave in r.get("arenas", []):
            lugar = next(e[1] for e in ESCENARIOS if e[0] == clave)
            txt.dibujar(surf, "¡Nuevo escenario!", 34, (130, 230, 130), (W // 2, y))
            txt.dibujar(surf, lugar, 34, COL["blanco"], (W // 2, y + 38))
            y += 90
        for clave in r.get("personajes", []):
            txt.dibujar(surf, f"¡Desbloqueaste a {PERSONAJES[clave]['nombre']}!", 34, (130, 230, 130), (W // 2, y))
            y += 54
        if r.get("record"):
            txt.dibujar(surf, "¡Nuevo récord de copas!", 34, COL["dorado"], (W // 2, y))
            y += 54
        for m in r.get("misiones", [])[:2]:
            txt.dibujar(surf, "Misión cumplida:", 24, (150, 220, 255), (W // 2, y), borde=None)
            txt.dibujar(surf, m, 24, (150, 220, 255), (W // 2, y + 28), borde=None)
            y += 70
        if self.t_fin > 0.8:
            if r.get("cantaro"):
                dibujar_boton(surf, txt, BTN_FIN_ABRIR, "Abrir cántaro", color=(176, 98, 56), tam=36)
                dibujar_boton(surf, txt, BTN_FIN_SEGUIR, "Continuar", tam=36)
            else:
                dibujar_boton(surf, txt, BTN_FIN_SEGUIR.move(-175, 0), "Continuar", tam=36)


# ── Bucle principal (async para que también corra en el navegador) ───────────
async def main():
    try:
        pygame.mixer.pre_init(44100, -16, 2, 512)
    except Exception:
        pass
    pygame.init()
    pantalla = pygame.display.set_mode((W, H))
    pygame.display.set_caption("Juego de cartas — prototipo")
    juego = Juego(Recursos())
    reloj = pygame.time.Clock()
    while True:
        dt = min(reloj.tick(FPS) / 1000.0, 0.05)
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit()
                return
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                juego.click(ev.pos)
            elif ev.type == pygame.KEYDOWN:
                juego.tecla(ev.key)
        juego.update(dt)
        juego.draw(pantalla, pygame.mouse.get_pos())
        pygame.display.flip()
        await asyncio.sleep(0)


if __name__ == "__main__":
    asyncio.run(main())
