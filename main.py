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

import pygame

# ── Ajustes generales ────────────────────────────────────────────────────────
W, H = 1280, 720
FPS = 60
BASE = os.path.dirname(os.path.abspath(__file__))

CAMPO_TOP = 96                 # debajo de la barra superior
CAMPO_BOT = H - 196            # encima del panel de cartas
CENTRO_Y = (CAMPO_TOP + CAMPO_BOT) // 2
Y_MIN = CAMPO_TOP + 110        # hasta dónde pueden subir los pies de una unidad
Y_MAX = CAMPO_BOT - 12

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
    ("santa_ana", "Parque Libertad", "Santa Ana"),
    ("san_salvador", "Plaza Gerardo Barrios", "San Salvador"),
    ("potrero", "El potrero", "Campo"),
]


def rect_escenario(i):
    return pygame.Rect(140 + i * 340, 546, 320, 152)


# Panel de cartas
CARTA_W, CARTA_H, CARTA_SEP = 118, 158, 14
CARTAS_X = 470
CARTAS_Y = CAMPO_BOT + 22


def rect_carta(i):
    return pygame.Rect(CARTAS_X + i * (CARTA_W + CARTA_SEP), CARTAS_Y, CARTA_W, CARTA_H)


def zona_valida(equipo, x, y):
    if not (Y_MIN <= y <= Y_MAX):
        return False
    if equipo == 0:
        return 150 <= x <= W // 2 - 20
    return W // 2 + 20 <= x <= W - 150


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


def barra(surf, x, y, w, h, ratio, color, fondo=(30, 22, 18)):
    pygame.draw.rect(surf, fondo, (x - 1, y - 1, w + 2, h + 2), border_radius=3)
    if ratio > 0:
        pygame.draw.rect(surf, color, (x, y, max(1, int(w * ratio)), h), border_radius=3)


def marco(s):
    """Barra superior y panel inferior, iguales en todos los escenarios."""
    for y in range(CAMPO_TOP + 10, CAMPO_BOT, 22):                 # línea del centro
        pygame.draw.line(s, (235, 235, 220), (W // 2, y), (W // 2, y + 10), 2)
    pygame.draw.rect(s, COL["hud"], (0, 0, W, CAMPO_TOP - 24))
    pygame.draw.rect(s, COL["panel"], (0, CAMPO_BOT, W, H - CAMPO_BOT))
    pygame.draw.line(s, COL["dorado"], (0, CAMPO_BOT), (W, CAMPO_BOT), 3)
    pygame.draw.line(s, COL["dorado"], (0, CAMPO_TOP - 24), (W, CAMPO_TOP - 24), 2)
    return s


def crear_fondo(imagen=None):
    s = pygame.Surface((W, H))
    if imagen is not None:
        s.fill(COL["hud"])
        s.blit(imagen, (0, CAMPO_TOP - 24))
        return marco(s)
    rng = random.Random(3)
    s.fill(COL["pasto"])
    for i in range(0, W, 80):
        if (i // 80) % 2:
            pygame.draw.rect(s, COL["pasto2"], (i, CAMPO_TOP, 80, CAMPO_BOT - CAMPO_TOP))
    # Florecitas
    for _ in range(140):
        x = rng.randint(0, W)
        y = rng.randint(CAMPO_TOP + 40, CAMPO_BOT - 6)
        if abs(y - CENTRO_Y) < 60:
            continue
        c = rng.choice([(250, 230, 90), (250, 250, 250), (240, 120, 160), (120, 190, 80)])
        pygame.draw.circle(s, c, (x, y), rng.choice([2, 2, 3]))
    # Camino de tierra
    arriba, abajo = [], []
    for x in range(0, W + 41, 40):
        ola = math.sin(x / 140) * 6
        arriba.append((x, CENTRO_Y - 48 + ola))
        abajo.append((x, CENTRO_Y + 48 + ola * 0.6))
    pygame.draw.polygon(s, COL["camino"], arriba + abajo[::-1])
    pygame.draw.lines(s, COL["camino_borde"], False, arriba, 4)
    pygame.draw.lines(s, COL["camino_borde"], False, abajo, 4)
    for _ in range(70):
        x = rng.randint(0, W)
        y = rng.randint(CENTRO_Y - 38, CENTRO_Y + 38)
        pygame.draw.ellipse(s, (182, 150, 106), (x, y, rng.randint(6, 14), rng.randint(4, 8)))
    # Árboles en la orilla de arriba
    for x in range(40, W, 130):
        x += rng.randint(-20, 20)
        y = CAMPO_TOP + rng.randint(4, 16)
        pygame.draw.rect(s, (96, 64, 40), (x - 5, y, 10, 26))
        for dx, dy, r, c in ((-16, -4, 22, (44, 96, 46)), (16, -4, 22, (44, 96, 46)),
                             (0, -18, 26, (54, 112, 52)), (-6, -24, 12, (78, 140, 70))):
            pygame.draw.circle(s, c, (x + dx, y + dy), r)
    # Seto de abajo
    for x in range(0, W, 26):
        pygame.draw.circle(s, (52, 106, 50), (x + 13, CAMPO_BOT + 2), 16)
    return marco(s)


# ── Sonidos ──────────────────────────────────────────────────────────────────
class Sonidos:
    """Efectos y música. Si no hay audio (o falta un archivo) el juego sigue sin sonido."""

    NOMBRES = ("carta", "sin_horchata", "cae", "machete", "zarpazo", "grunido", "ceniza", "risa",
               "fuego", "lamento", "piedra", "golpe", "muere", "casa_cae", "victoria", "derrota")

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

            rh = 100
            rw = round(iw * rh / ih)
            if rw > 108:
                rw, rh = 108, round(ih * 108 / iw)
            self.retratos[clave] = pygame.transform.smoothscale(img, (rw, rh))
            self.grandes[clave] = pygame.transform.smoothscale(img, (round(iw * 200 / ih), 200))

            sw = int(base.get_width() * 0.75)
            sombra = pygame.Surface((sw, 16), pygame.SRCALPHA)
            pygame.draw.ellipse(sombra, (0, 0, 0, 80), sombra.get_rect())
            self.sombras[clave] = sombra

        self.fondos, self.miniaturas = {}, {}
        alto_campo = CAMPO_BOT - (CAMPO_TOP - 24)
        for clave, _, _ in ESCENARIOS:
            ruta = os.path.join(BASE, "assets", "escenarios", f"{clave}.jpg")
            imagen = pygame.image.load(ruta).convert() if os.path.exists(ruta) else None
            fondo = crear_fondo(imagen)
            self.fondos[clave] = fondo
            campo = fondo.subsurface((0, CAMPO_TOP - 24, W, alto_campo))
            self.miniaturas[clave] = pygame.transform.smoothscale(campo, (300, 106))
        self.velo = pygame.Surface((W, H), pygame.SRCALPHA)
        self.velo.fill((10, 6, 4, 170))
        alto_campo = CAMPO_BOT - CAMPO_TOP
        self.zona_ok = pygame.Surface((W // 2, alto_campo), pygame.SRCALPHA)
        self.zona_ok.fill((90, 230, 110, 45))
        self.zona_no = pygame.Surface((W // 2, alto_campo), pygame.SRCALPHA)
        self.zona_no.fill((200, 40, 40, 55))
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

    def __init__(self, x, y, objetivo, dano, tipo="fuego"):
        self.x, self.y = x, y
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
            juego.particulas += chispas(self.x, self.y, PERSONAJES["siguanaba"]["color"], 14)
        elif self.tipo == "ceniza":
            if vivo and isinstance(self.obj, Unidad):
                self.obj.ciego = 1.8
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


# ── Torres (casitas de adobe) ────────────────────────────────────────────────
class Torre:
    RADIO = 58
    ALCANCE = 240        # las casas tiran piedras a lo que se acerca
    DANO = 60
    CADENCIA = 1.0

    def __init__(self, equipo):
        self.equipo = equipo
        self.x = 100 if equipo == 0 else W - 100
        self.y = CENTRO_Y + 30          # base de la casa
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
        self.vida = max(0, self.vida - dano)
        self.temblor = 0.2
        px, py = self.punto_golpe()
        juego.particulas += chispas(px, py, (190, 120, 80), 6)
        juego.textos.append(TextoFlotante(px, py - 30, str(dano), (255, 230, 120)))
        if not self.viva:
            juego.sonar("casa_cae")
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
            juego.proyectiles.append(Proyectil(self.x, self.y - 100, obj, self.DANO, "piedra"))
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
        # Vida
        barra(surf, x - 60, y - 182, 120, 12, self.vida / self.max, col)
        txt.dibujar(surf, f"{self.vida}", 22, COL["blanco"], (x, y - 194))


# ── Unidades ─────────────────────────────────────────────────────────────────
class Unidad:
    APARECE = 0.35
    MUERE = 0.6
    GOLPE = 0.18
    ATERRIZA = 0.2

    def __init__(self, clave, equipo, x, y):
        d = PERSONAJES[clave]
        self.clave, self.d, self.equipo = clave, d, equipo
        self.x, self.y = float(x), float(y)
        self.vida = self.max = d["vida"]
        self.dir = 1 if equipo == 0 else -1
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
        return self.x + self.dir * self.d["alto"] * 0.3, self.y - self.d["alto"] * 0.65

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
        dano = round(d["dano"] / len(d["golpes"]))
        tipo = d["ataque"]
        hx, hy = self.punto_mano()
        if tipo in ("fuego", "ceniza"):
            juego.proyectiles.append(Proyectil(hx, hy, obj, dano, tipo))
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
        else:
            juego.efectos.append(Efecto("zarpazo", px, py, self.dir, (235, 45, 40), 0.3, espejo=n % 2 == 1))
            juego.particulas += chispas(px, py, (235, 60, 50), 8)
            juego.sonar("zarpazo", 0.8)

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
        fx = self.x + dx * self.dir
        fy = self.y + dy - alzar + caida

        # Sombra (más chica cuanto más alto va)
        sombra = rec.sombras[self.clave]
        enc = max(0.45, 1 - (alzar - dy) / 70)
        if enc < 0.98:
            sombra = pygame.transform.scale(sombra, (max(1, int(sombra.get_width() * enc)), sombra.get_height()))
        surf.blit(sombra, sombra.get_rect(center=(int(self.x + dx * self.dir), int(self.y))))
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


# ── Oponente (CPU) ───────────────────────────────────────────────────────────
class CPU:
    def __init__(self, rng):
        self.rng = rng
        self.espera = 4.0
        self.siguiente = rng.choice(ORDEN)

    def update(self, dt, juego):
        self.espera -= dt
        if self.espera > 0:
            return
        if juego.horchata[1] < PERSONAJES[self.siguiente]["costo"]:
            return
        amenazas = [u for u in juego.unidades if u.equipo == 0 and u.viva and u.x > W * 0.42]
        if amenazas:
            objetivo = min(amenazas, key=lambda u: W - u.x)
            x = self.rng.uniform(W * 0.62, W * 0.74)
            y = max(Y_MIN, min(Y_MAX, objetivo.y + self.rng.uniform(-30, 30)))
        else:
            x = self.rng.uniform(W * 0.68, W - 170)
            y = self.rng.uniform(Y_MIN + 10, Y_MAX - 20)
        juego.desplegar(self.siguiente, 1, x, y)
        self.siguiente = self.rng.choice(ORDEN)
        self.espera = self.rng.uniform(1.5, 3.5)


# ── Juego ────────────────────────────────────────────────────────────────────
class Juego:
    def __init__(self, recursos, semilla=None):
        self.rec = recursos
        self.rng = random.Random(semilla)
        if semilla is not None:
            random.seed(semilla)
        self.estado = "inicio"
        self.anim = 0.0
        self.escenario = 0
        self.reiniciar()

    def sonar(self, nombre, vol=1.0):
        self.rec.snd(nombre, vol)

    BOTON_SONIDO = (W - 38, 36)

    def reiniciar(self):
        self.unidades, self.proyectiles = [], []
        self.particulas, self.efectos, self.textos = [], [], []
        self.torres = [Torre(0), Torre(1)]
        self.horchata = [HORCHATA_INICIAL, HORCHATA_INICIAL]
        self.seleccion = None
        self.tiempo = float(DURACION)
        self.ganador = None
        self.t_fin = 0.0
        self.aviso = None
        self.cpu = CPU(self.rng)

    # Entrada
    def click(self, pos):
        if math.hypot(pos[0] - self.BOTON_SONIDO[0], pos[1] - self.BOTON_SONIDO[1]) < 24:
            self.rec.snd.alternar()
            return
        self.rec.snd.tocar_musica()
        if self.estado == "inicio":
            for i in range(len(ESCENARIOS)):
                if rect_escenario(i).collidepoint(pos):
                    self.empezar(i)
            return
        if self.estado == "fin":
            if self.t_fin > 0.8:
                self.estado = "inicio"          # volver a elegir escenario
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
                self.aviso = ("Solo podés jugar en tu lado del campo", 1.5)

    def empezar(self, escenario):
        self.escenario = escenario
        self.reiniciar()
        self.estado = "jugando"
        self.sonar("carta", 0.7)

    def elegir(self, i):
        if self.seleccion == i:
            self.seleccion = None
        elif self.horchata[0] >= PERSONAJES[ORDEN[i]]["costo"]:
            self.seleccion = i
            self.sonar("carta", 0.6)
        else:
            self.aviso = ("Te falta fresco de horchata", 1.2)
            self.sonar("sin_horchata", 0.6)

    def tecla(self, key):
        if key == pygame.K_r:
            self.reiniciar()
            self.estado = "jugando"
        elif key == pygame.K_ESCAPE:
            self.seleccion = None
        elif key == pygame.K_m:
            self.rec.snd.alternar()
        elif self.estado == "jugando" and pygame.K_1 <= key <= pygame.K_4:
            self.elegir(key - pygame.K_1)
        elif self.estado == "inicio" and key in (pygame.K_SPACE, pygame.K_RETURN):
            self.empezar(self.escenario)
        elif self.estado == "fin" and key in (pygame.K_SPACE, pygame.K_RETURN):
            self.click((0, 0))

    def desplegar(self, clave, equipo, x, y):
        costo = PERSONAJES[clave]["costo"]
        if self.horchata[equipo] < costo or not zona_valida(equipo, x, y):
            return False
        self.horchata[equipo] -= costo
        self.unidades.append(Unidad(clave, equipo, x, y))
        self.sonar(PERSONAJES[clave]["voz"], 0.8 if equipo == 0 else 0.55)
        return True

    # Lógica
    def update(self, dt):
        self.anim += dt
        if self.aviso:
            texto, t = self.aviso
            self.aviso = (texto, t - dt) if t - dt > 0 else None
        if self.estado == "inicio":
            return
        self.particulas = [p for p in self.particulas if p.update(dt)]
        self.efectos = [e for e in self.efectos if e.update(dt)]
        self.textos = [t for t in self.textos if t.update(dt)]
        for t in self.torres:
            t.update(dt, self)
        if self.estado == "fin":
            self.t_fin += dt
            return

        self.tiempo -= dt
        for i in (0, 1):
            self.horchata[i] = min(HORCHATA_MAX, self.horchata[i] + HORCHATA_POR_SEG * dt)
        if self.seleccion is not None and self.horchata[0] < PERSONAJES[ORDEN[self.seleccion]]["costo"]:
            self.seleccion = None
        self.cpu.update(dt, self)
        self.unidades = [u for u in self.unidades if u.update(dt, self)]
        self.proyectiles = [p for p in self.proyectiles if p.update(dt, self)]

        caidas = [not t.viva for t in self.torres]
        if any(caidas):
            self.terminar(None if all(caidas) else (1 if caidas[0] else 0))
        elif self.tiempo <= 0:
            self.tiempo = 0
            a, b = self.torres[0].vida, self.torres[1].vida
            self.terminar(None if a == b else (0 if a > b else 1))

    def terminar(self, ganador):
        for u in self.unidades:          # que nadie quede congelado cayendo del cielo
            u.aparece = 0
        self.estado = "fin"
        self.ganador = ganador
        if ganador == 0:
            self.sonar("victoria")
        elif ganador == 1:
            self.sonar("derrota")
        self.seleccion = None
        self.t_fin = 0.0

    # Dibujo
    def draw(self, surf, mouse=(0, 0)):
        rec, txt = self.rec, self.rec.txt
        surf.blit(rec.fondos[ESCENARIOS[self.escenario][0]], (0, 0))

        if self.estado == "inicio":
            self.draw_inicio(surf)
            return

        if self.seleccion is not None:
            surf.blit(rec.zona_ok, (0, CAMPO_TOP))
            surf.blit(rec.zona_no, (W // 2, CAMPO_TOP))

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

        if self.seleccion is not None and zona_valida(0, *mouse):
            fantasma = rec.fantasmas[ORDEN[self.seleccion]]
            surf.blit(fantasma, fantasma.get_rect(midbottom=mouse))

        self.draw_hud(surf)
        self.draw_panel(surf, mouse)

        if not self.unidades and self.seleccion is None and self.estado == "jugando" and self.tiempo > DURACION - 12:
            txt.dibujar(surf, "Elegí una carta y tocá tu lado del campo", 34, COL["blanco"], (W // 2, CAMPO_TOP + 40))
        if self.aviso:
            txt.dibujar(surf, self.aviso[0], 34, (255, 200, 120), (W // 2, CAMPO_BOT - 30))

        if self.estado == "fin":
            self.draw_fin(surf)

    def draw_hud(self, surf):
        txt = self.rec.txt
        txt.dibujar(surf, "JUEGO DE CARTAS", 30, COL["dorado"], (24, 36), "midleft")
        _, lugar, ciudad = ESCENARIOS[self.escenario]
        txt.dibujar(surf, f"{lugar}  ·  {ciudad}", 22, COL["gris"], (24, 58), "midleft", borde=None)
        mins, segs = divmod(int(math.ceil(self.tiempo)), 60)
        color = (255, 120, 100) if self.tiempo < 30 else COL["blanco"]
        txt.dibujar(surf, f"{mins}:{segs:02d}", 52, color, (W // 2, 38))
        txt.dibujar(surf, "Rival (CPU)", 26, COL["rival"], (W - 220, 30), "midright")
        dibujar_taza(surf, W - 190, 34, 22)
        txt.dibujar(surf, f"{int(self.horchata[1])}", 30, COL["blanco"], (W - 164, 36), "midleft")
        dibujar_bocina(surf, *self.BOTON_SONIDO, self.rec.snd.mudo)

    def draw_panel(self, surf, mouse):
        rec, txt = self.rec, self.rec.txt
        # Barra de horchata
        txt.dibujar(surf, "Fresco de Horchata", 28, COL["horchata"], (100, CAMPO_BOT + 52), "midleft")
        dibujar_taza(surf, 56, CAMPO_BOT + 100, 40)
        txt.dibujar(surf, str(int(self.horchata[0])), 40, COL["blanco"], (56, CAMPO_BOT + 104))
        x0, y0, seg_w, seg_h = 100, CAMPO_BOT + 80, 32, 40
        for i in range(int(HORCHATA_MAX)):
            r = pygame.Rect(x0 + i * (seg_w + 3), y0, seg_w, seg_h)
            pygame.draw.rect(surf, (28, 20, 16), r, border_radius=5)
            lleno = max(0.0, min(1.0, self.horchata[0] - i))
            if lleno > 0:
                alto = int(seg_h * lleno)
                color = COL["horchata"] if lleno >= 1 else (190, 168, 132)
                pygame.draw.rect(surf, color, (r.x, r.bottom - alto, seg_w, alto), border_radius=5)
            pygame.draw.rect(surf, COL["horchata_osc"], r, 2, border_radius=5)
        txt.dibujar(surf, "+1 cada 2 segundos  ·  máximo 10", 22, COL["gris"], (100, CAMPO_BOT + 140), "midleft", borde=None)

        # Cartas
        for i, clave in enumerate(ORDEN):
            d = PERSONAJES[clave]
            r = rect_carta(i)
            elegida = self.seleccion == i
            if elegida:
                r = r.move(0, -14)
            encima = r.collidepoint(mouse)
            puede = self.horchata[0] >= d["costo"]
            pygame.draw.rect(surf, d["fondo"], r, border_radius=10)
            pygame.draw.rect(surf, tuple(min(255, c + 30) for c in d["fondo"]), (r.x + 5, r.y + 5, r.w - 10, r.h - 46), border_radius=8)
            retrato = rec.retratos[clave]
            surf.blit(retrato, retrato.get_rect(midbottom=(r.centerx, r.bottom - 34)))
            pygame.draw.rect(surf, (24, 18, 14), (r.x, r.bottom - 36, r.w, 36), border_bottom_left_radius=10,
                             border_bottom_right_radius=10)
            txt.dibujar(surf, d["nombre"], 21, COL["blanco"], (r.centerx, r.bottom - 18), borde=None)
            if not puede:
                surf.blit(rec.carta_apagada, r)
                falta = d["costo"] - self.horchata[0]
                txt.dibujar(surf, f"faltan {math.ceil(falta * 2)} s", 22, COL["blanco"], (r.centerx, r.centery - 6))
            borde = COL["dorado"] if elegida else ((230, 230, 230) if encima and puede else (16, 12, 10))
            pygame.draw.rect(surf, borde, r, 4 if elegida else 3, border_radius=10)
            # Costo
            pygame.draw.circle(surf, (40, 28, 20), (r.x + 20, r.y + 22), 19)
            pygame.draw.circle(surf, COL["horchata"] if puede else COL["gris"], (r.x + 20, r.y + 22), 19, 3)
            txt.dibujar(surf, str(d["costo"]), 32, COL["blanco"], (r.x + 20, r.y + 24))
            txt.dibujar(surf, str(i + 1), 20, COL["gris"], (r.right - 12, r.y + 14), borde=None)

        # Ayuda
        ax = rect_carta(len(ORDEN) - 1).right + 30
        lineas = ["Cómo jugar:", "1. Tocá una carta", "2. Tocá tu lado (verde)",
                  "Teclas 1-4: cartas", "R: reiniciar  ·  M: sonido"]
        if self.seleccion is not None:
            d = PERSONAJES[ORDEN[self.seleccion]]
            lineas = [d["nombre"], d["rol"], f"Vida {d['vida']}  ·  Daño {d['dano']}",
                      "Tocá el lado verde", "para soltarlo"]
        for n, linea in enumerate(lineas):
            txt.dibujar(surf, linea, 26 if n == 0 else 23, COL["dorado"] if n == 0 else COL["blanco"],
                        (ax, CAMPO_BOT + 40 + n * 28), "midleft", borde=None)

    def draw_inicio(self, surf):
        rec, txt = self.rec, self.rec.txt
        surf.blit(rec.velo, (0, 0))
        pygame.draw.rect(surf, (16, 12, 10), (0, 0, W, CAMPO_TOP - 22))
        pygame.draw.rect(surf, (16, 12, 10), (0, CAMPO_BOT - 2, W, H - CAMPO_BOT + 2))
        txt.dibujar(surf, "JUEGO DE CARTAS", 92, COL["dorado"], (W // 2, 110), grosor=4)
        txt.dibujar(surf, "Leyendas y personajes de El Salvador  ·  prototipo", 34, COL["blanco"], (W // 2, 170))
        n = len(ORDEN)
        for i, clave in enumerate(ORDEN):
            d = PERSONAJES[clave]
            cx = W // 2 + (i - (n - 1) / 2) * 270
            img = rec.grandes[clave]
            salto = math.sin(self.anim * 2 + i) * 6
            surf.blit(img, img.get_rect(midbottom=(cx, 414 + salto)))
            txt.dibujar(surf, d["nombre"], 34, COL["blanco"], (cx, 442))
            linea = f"{d['costo']}  ·  {d['rol']}"
            ancho = txt.render(linea, 24, COL["horchata"]).get_width() + 26
            x0 = cx - ancho / 2
            dibujar_taza(surf, x0 + 9, 474, 18)
            txt.dibujar(surf, linea, 24, COL["horchata"], (x0 + 26, 476), "midleft")
        brillo = COL["dorado"] if int(self.anim * 2) % 2 == 0 else COL["blanco"]
        txt.dibujar(surf, "Elegí dónde pelear", 36, brillo, (W // 2, 522))
        mouse = pygame.mouse.get_pos() if pygame.display.get_init() else (0, 0)
        for i, (clave, lugar, ciudad) in enumerate(ESCENARIOS):
            r = rect_escenario(i)
            encima = r.collidepoint(mouse)
            pygame.draw.rect(surf, (40, 30, 22), r, border_radius=10)
            surf.blit(rec.miniaturas[clave], (r.x + 10, r.y + 8))
            pygame.draw.rect(surf, COL["dorado"] if encima else (90, 70, 50), r, 4 if encima else 2, border_radius=10)
            txt.dibujar(surf, lugar, 26, COL["blanco"], (r.centerx, r.y + 126), borde=None)
            txt.dibujar(surf, ciudad, 20, COL["horchata"], (r.centerx, r.y + 144), borde=None)

    def draw_fin(self, surf):
        txt = self.rec.txt
        surf.blit(self.rec.velo, (0, 0))
        if self.ganador == 0:
            titulo, color, sub = "¡GANASTE!", COL["dorado"], "Botaste la casa del rival"
        elif self.ganador == 1:
            titulo, color, sub = "PERDISTE", COL["rival"], "Te botaron la casa"
        else:
            titulo, color, sub = "EMPATE", COL["blanco"], "Se acabó el tiempo parejos"
        if self.tiempo <= 0 and self.ganador is not None and all(t.viva for t in self.torres):
            sub = "Se acabó el tiempo: gana quien tiene más vida en su casa"
        txt.dibujar(surf, titulo, 110, color, (W // 2, H // 2 - 70), grosor=4)
        txt.dibujar(surf, sub, 36, COL["blanco"], (W // 2, H // 2 + 10))
        txt.dibujar(surf, f"Tu casa: {self.torres[0].vida}   ·   Casa rival: {self.torres[1].vida}", 30,
                    COL["gris"], (W // 2, H // 2 + 56))
        if self.t_fin > 0.8:
            txt.dibujar(surf, "Tocá para volver a jugar", 40, COL["dorado"], (W // 2, H // 2 + 130))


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
