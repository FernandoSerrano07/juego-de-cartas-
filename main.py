import pygame
import sys
import time
import math
import random

# ── Inicialización ──────────────────────────────────────────────────────────
pygame.init()
pygame.font.init()

W, H = 1280, 720
screen = pygame.display.set_mode((W, H))
pygame.display.set_caption("Leyendas SV")
clock = pygame.time.Clock()

# ── Colores ─────────────────────────────────────────────────────────────────
C = {
    "bg":          (20,  15,  35),
    "lane_l":      (30,  60,  30),
    "lane_r":      (60,  20,  20),
    "ui_bg":       (10,  10,  25),
    "horchata":    (210, 140,  60),
    "horchata_e":  (60,  40,  20),
    "white":       (255, 255, 255),
    "black":       (0,   0,   0),
    "gold":        (255, 200,  40),
    "red":         (220,  50,  50),
    "green":       (50,  200,  80),
    "blue":        (60,  120, 220),
    "purple":      (160,  60, 220),
    "gray":        (120, 120, 120),
    "dark_gray":   (50,   50,  50),
    "hp_green":    (40,  200,  80),
    "hp_red":      (220,  50,  50),
    "tower_l":     (40,  180,  80),
    "tower_r":     (220,  60,  60),
    "shadow":      (0,    0,   0, 100),
}

# ── Fuentes ─────────────────────────────────────────────────────────────────
F = {
    "big":    pygame.font.SysFont("Arial", 36, bold=True),
    "med":    pygame.font.SysFont("Arial", 24, bold=True),
    "sm":     pygame.font.SysFont("Arial", 18),
    "tiny":   pygame.font.SysFont("Arial", 14),
    "title":  pygame.font.SysFont("Arial", 52, bold=True),
}

# ── Datos de personajes ──────────────────────────────────────────────────────
CARDS = {
    "cipitio": {
        "name": "El Cipitío",
        "cost": 2,
        "hp": 300,
        "dmg": 60,
        "speed": 2.2,
        "range": 35,
        "atk_speed": 0.9,
        "color": (200, 140, 60),
        "accent": (255, 200, 80),
        "size": 28,
        "emoji": "🧢",
        "desc": "Rápido y evasivo",
    },
    "siguanaba": {
        "name": "La Siguanaba",
        "cost": 4,
        "hp": 500,
        "dmg": 90,
        "speed": 1.2,
        "range": 120,
        "atk_speed": 1.5,
        "color": (60, 20, 80),
        "accent": (140, 60, 220),
        "size": 36,
        "emoji": "👻",
        "desc": "Confunde de lejos",
    },
    "cadejo": {
        "name": "El Cadejo Negro",
        "cost": 5,
        "hp": 900,
        "dmg": 130,
        "speed": 1.0,
        "range": 45,
        "atk_speed": 1.8,
        "color": (30, 20, 40),
        "accent": (220, 50, 50),
        "size": 44,
        "emoji": "🐕",
        "desc": "Tanque brutal",
    },
    "lencho": {
        "name": "Don Lencho",
        "cost": 3,
        "hp": 450,
        "dmg": 110,
        "speed": 1.5,
        "range": 50,
        "atk_speed": 1.2,
        "color": (140, 80, 40),
        "accent": (220, 180, 60),
        "size": 38,
        "emoji": "🌾",
        "desc": "Golpe de machete",
    },
}

CARD_ORDER = ["cipitio", "siguanaba", "cadejo", "lencho"]

# ── Clase Partícula ──────────────────────────────────────────────────────────
class Particle:
    def __init__(self, x, y, color, vx=None, vy=None, life=0.5, size=4):
        self.x = x
        self.y = y
        self.color = color
        self.vx = vx if vx is not None else random.uniform(-3, 3)
        self.vy = vy if vy is not None else random.uniform(-4, 0)
        self.life = life
        self.max_life = life
        self.size = size

    def update(self, dt):
        self.x += self.vx
        self.y += self.vy
        self.vy += 0.15
        self.life -= dt

    def draw(self, surf):
        alpha = max(0, self.life / self.max_life)
        r = int(self.size * alpha)
        if r < 1:
            return
        c = tuple(min(255, int(v * (0.5 + 0.5 * alpha))) for v in self.color[:3])
        pygame.draw.circle(surf, c, (int(self.x), int(self.y)), r)

# ── Clase Proyectil ──────────────────────────────────────────────────────────
class Projectile:
    def __init__(self, x, y, tx, ty, color, dmg, owner_team):
        self.x = x
        self.y = y
        dx = tx - x
        dy = ty - y
        dist = max(1, math.hypot(dx, dy))
        speed = 5
        self.vx = dx / dist * speed
        self.vy = dy / dist * speed
        self.color = color
        self.dmg = dmg
        self.owner_team = owner_team
        self.alive = True
        self.size = 6

    def update(self):
        self.x += self.vx
        self.y += self.vy
        if self.x < 0 or self.x > W or self.y < 0 or self.y > H:
            self.alive = False

    def draw(self, surf):
        pygame.draw.circle(surf, self.color, (int(self.x), int(self.y)), self.size)
        pygame.draw.circle(surf, C["white"], (int(self.x), int(self.y)), self.size - 2)

# ── Clase Unidad ─────────────────────────────────────────────────────────────
class Unit:
    def __init__(self, card_key, team, x, y):
        d = CARDS[card_key]
        self.card_key = card_key
        self.team = team          # 0 = izquierda (jugador), 1 = derecha (CPU/rival)
        self.x = float(x)
        self.y = float(y)
        self.hp = d["hp"]
        self.max_hp = d["hp"]
        self.dmg = d["dmg"]
        self.speed = d["speed"]
        self.range = d["range"]
        self.atk_speed = d["atk_speed"]
        self.color = d["color"]
        self.accent = d["accent"]
        self.size = d["size"]
        self.name = d["name"]
        self.alive = True
        self.atk_timer = 0.0
        self.target = None
        self.anim_t = random.uniform(0, math.pi * 2)
        self.hit_flash = 0.0
        self.is_range = d["range"] > 60

    def find_target(self, enemies, enemy_tower):
        """Encuentra el enemigo más cercano."""
        best = None
        best_dist = float("inf")
        for e in enemies:
            if e.alive:
                d = math.hypot(e.x - self.x, e.y - self.y)
                if d < best_dist:
                    best_dist = d
                    best = e
        # También puede atacar la torre enemiga
        tx = enemy_tower["x"]
        ty = enemy_tower["y"]
        td = math.hypot(tx - self.x, ty - self.y)
        if best is None or td < best_dist:
            best = "tower"
            best_dist = td
        self.target = best

    def move_towards_target(self, enemies, enemy_tower):
        if self.target is None or (self.target == "tower"):
            # Avanzar hacia la torre enemiga
            tx = enemy_tower["x"]
            ty = enemy_tower["y"]
        elif not self.target.alive:
            self.target = None
            return
        else:
            tx = self.target.x
            ty = self.target.y

        dx = tx - self.x
        dy = ty - self.y
        dist = math.hypot(dx, dy)

        if dist > self.range:
            self.x += (dx / dist) * self.speed
            self.y += (dy / dist) * self.speed

    def attack(self, enemies, enemy_tower, dt, particles, projectiles):
        self.atk_timer += dt
        if self.atk_timer < self.atk_speed:
            return

        # Buscar objetivo en rango
        for e in enemies:
            if e.alive:
                d = math.hypot(e.x - self.x, e.y - self.y)
                if d <= self.range:
                    self.atk_timer = 0
                    if self.is_range:
                        # Proyectil
                        projectiles.append(Projectile(
                            self.x, self.y - self.size,
                            e.x, e.y,
                            self.accent, self.dmg, self.team
                        ))
                    else:
                        e.hp -= self.dmg
                        e.hit_flash = 0.2
                        # Partículas de impacto
                        for _ in range(8):
                            particles.append(Particle(e.x, e.y, self.accent, size=5))
                    return

        # Atacar torre si está en rango
        tx = enemy_tower["x"]
        ty = enemy_tower["y"]
        if math.hypot(tx - self.x, ty - self.y) <= self.range + 30:
            self.atk_timer = 0
            enemy_tower["hp"] -= self.dmg
            for _ in range(6):
                particles.append(Particle(tx, ty, C["gold"], size=4))

    def update(self, dt, enemies, enemy_tower, particles, projectiles):
        if not self.alive:
            return
        self.anim_t += dt * 3
        self.hit_flash = max(0, self.hit_flash - dt)
        if self.hp <= 0:
            self.alive = False
            for _ in range(15):
                particles.append(Particle(
                    self.x, self.y, self.color,
                    vx=random.uniform(-4, 4),
                    vy=random.uniform(-5, -1),
                    life=0.8, size=6
                ))
            return
        self.find_target(enemies, enemy_tower)
        self.move_towards_target(enemies, enemy_tower)
        self.attack(enemies, enemy_tower, dt, particles, projectiles)

    def draw(self, surf):
        if not self.alive:
            return
        bob = math.sin(self.anim_t) * 2
        cx = int(self.x)
        cy = int(self.y + bob)
        s = self.size

        # Sombra
        pygame.draw.ellipse(surf, (0, 0, 0), (cx - s, cy + s - 4, s * 2, 8))

        # Cuerpo
        col = C["white"] if self.hit_flash > 0 else self.color
        pygame.draw.circle(surf, col, (cx, cy), s)
        pygame.draw.circle(surf, self.accent, (cx, cy), s, 3)

        # Emoji del personaje
        txt = F["sm"].render(CARDS[self.card_key]["emoji"], True, C["white"])
        surf.blit(txt, (cx - txt.get_width() // 2, cy - txt.get_height() // 2))

        # Barra de HP
        bar_w = s * 2
        bar_h = 5
        bx = cx - s
        by = cy - s - 10
        pygame.draw.rect(surf, C["dark_gray"], (bx, by, bar_w, bar_h))
        hp_ratio = max(0, self.hp / self.max_hp)
        hp_col = C["hp_green"] if hp_ratio > 0.5 else C["hp_red"]
        pygame.draw.rect(surf, hp_col, (bx, by, int(bar_w * hp_ratio), bar_h))

        # Indicador de equipo
        team_col = C["tower_l"] if self.team == 0 else C["tower_r"]
        pygame.draw.circle(surf, team_col, (cx, cy - s - 15), 4)


# ── Clase Torre ──────────────────────────────────────────────────────────────
def make_tower(team):
    x = 80 if team == 0 else W - 80
    return {
        "x": x, "y": H // 2,
        "hp": 2000, "max_hp": 2000,
        "team": team,
        "color": C["tower_l"] if team == 0 else C["tower_r"],
    }

def draw_tower(surf, t):
    x, y = t["x"], t["y"]
    col = t["color"]
    # Torre
    pygame.draw.rect(surf, col, (x - 25, y - 70, 50, 120), border_radius=6)
    pygame.draw.rect(surf, C["gold"], (x - 25, y - 70, 50, 120), 3, border_radius=6)
    # Almenas
    for i in range(3):
        pygame.draw.rect(surf, col, (x - 20 + i * 18, y - 85, 12, 18))
    # HP bar
    bw = 80
    bx = x - bw // 2
    by = y + 60
    pygame.draw.rect(surf, C["dark_gray"], (bx, by, bw, 10), border_radius=4)
    ratio = max(0, t["hp"] / t["max_hp"])
    hcol = C["hp_green"] if ratio > 0.4 else C["hp_red"]
    pygame.draw.rect(surf, hcol, (bx, by, int(bw * ratio), 10), border_radius=4)
    # Texto HP
    ht = F["tiny"].render(f"{max(0,t['hp'])}/{t['max_hp']}", True, C["white"])
    surf.blit(ht, (x - ht.get_width() // 2, by + 12))


# ── Panel de cartas ──────────────────────────────────────────────────────────
CARD_W, CARD_H = 130, 170
CARD_Y = H - CARD_H - 20
CARD_GAP = 20

def card_positions():
    total = len(CARD_ORDER) * CARD_W + (len(CARD_ORDER) - 1) * CARD_GAP
    start = (W - total) // 2
    return [(start + i * (CARD_W + CARD_GAP), CARD_Y) for i in range(len(CARD_ORDER))]

def draw_cards(surf, horchata, selected, hover):
    positions = card_positions()
    for i, key in enumerate(CARD_ORDER):
        d = CARDS[key]
        cx, cy = positions[i]
        can_play = horchata >= d["cost"]
        is_sel = selected == i
        is_hov = hover == i

        # Fondo carta
        col = d["color"] if can_play else C["dark_gray"]
        alpha_surf = pygame.Surface((CARD_W, CARD_H), pygame.SRCALPHA)
        alpha_surf.fill((*col, 200))
        surf.blit(alpha_surf, (cx, cy))

        # Borde
        bcol = C["gold"] if is_sel else (d["accent"] if is_hov else C["gray"])
        bw = 3 if is_sel or is_hov else 2
        pygame.draw.rect(surf, bcol, (cx, cy, CARD_W, CARD_H), bw, border_radius=8)

        # Emoji grande
        em = F["big"].render(d["emoji"], True, C["white"])
        surf.blit(em, (cx + CARD_W // 2 - em.get_width() // 2, cy + 15))

        # Nombre
        nm = F["tiny"].render(d["name"], True, C["white"])
        surf.blit(nm, (cx + CARD_W // 2 - nm.get_width() // 2, cy + 65))

        # Descripción
        ds = F["tiny"].render(d["desc"], True, C["gray"])
        surf.blit(ds, (cx + CARD_W // 2 - ds.get_width() // 2, cy + 85))

        # Costo en horchata
        cost_col = C["horchata"] if can_play else C["gray"]
        pygame.draw.circle(surf, cost_col, (cx + CARD_W - 20, cy + 20), 16)
        ct = F["med"].render(str(d["cost"]), True, C["white"])
        surf.blit(ct, (cx + CARD_W - 20 - ct.get_width() // 2,
                       cy + 20 - ct.get_height() // 2))

        # Oscurecer si no se puede jugar
        if not can_play:
            dark = pygame.Surface((CARD_W, CARD_H), pygame.SRCALPHA)
            dark.fill((0, 0, 0, 100))
            surf.blit(dark, (cx, cy))


# ── Barra de Fresco de Horchata ──────────────────────────────────────────────
def draw_horchata_bar(surf, horchata, max_horchata=10):
    bx, by = 20, H - 50
    bw, bh = 300, 30
    # Fondo
    pygame.draw.rect(surf, C["ui_bg"], (bx - 5, by - 25, bw + 10, bh + 30), border_radius=8)
    # Label
    lbl = F["sm"].render("🍹 Fresco de Horchata", True, C["horchata"])
    surf.blit(lbl, (bx, by - 22))
    # Segmentos
    seg_w = (bw - 2) // max_horchata
    for i in range(max_horchata):
        sx = bx + i * (seg_w + 1)
        filled = i < int(horchata)
        partial = i == int(horchata) and horchata % 1 > 0
        col = C["horchata"] if filled else C["horchata_e"]
        pygame.draw.rect(surf, col, (sx, by, seg_w, bh), border_radius=4)
        if partial:
            pw = int(seg_w * (horchata % 1))
            pygame.draw.rect(surf, C["horchata"], (sx, by, pw, bh), border_radius=4)
    # Número
    nt = F["med"].render(f"{horchata:.1f}", True, C["white"])
    surf.blit(nt, (bx + bw + 10, by + 4))


# ── Fondo del campo ──────────────────────────────────────────────────────────
def draw_battlefield(surf):
    # Cielo
    surf.fill((30, 20, 50))
    # Suelo
    pygame.draw.rect(surf, (25, 55, 25), (0, H // 2 - 60, W, H // 2 + 60))
    # Línea central
    pygame.draw.line(surf, (60, 60, 60), (W // 2, 0), (W // 2, H), 2)
    # Zona izquierda (verde)
    pygame.draw.rect(surf, (20, 80, 30), (0, H // 2 - 60, W // 2, 120), 2)
    # Zona derecha (roja)
    pygame.draw.rect(surf, (80, 20, 20), (W // 2, H // 2 - 60, W // 2, 120), 2)
    # Título del juego
    tit = F["title"].render("⚔ LEYENDAS SV ⚔", True, C["gold"])
    surf.blit(tit, (W // 2 - tit.get_width() // 2, 10))


# ── Pantalla de resultado ────────────────────────────────────────────────────
def draw_result(surf, winner):
    overlay = pygame.Surface((W, H), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 160))
    surf.blit(overlay, (0, 0))
    if winner == 0:
        msg = "🏆 ¡GANASTE! 🏆"
        col = C["gold"]
    else:
        msg = "💀 PERDISTE 💀"
        col = C["red"]
    t1 = F["title"].render(msg, True, col)
    t2 = F["med"].render("Presiona R para reiniciar", True, C["white"])
    surf.blit(t1, (W // 2 - t1.get_width() // 2, H // 2 - 60))
    surf.blit(t2, (W // 2 - t2.get_width() // 2, H // 2 + 20))


# ── IA simple del oponente ───────────────────────────────────────────────────
class SimpleAI:
    def __init__(self):
        self.timer = random.uniform(3, 6)

    def update(self, dt, horchata, units, towers, particles, projectiles):
        self.timer -= dt
        if self.timer > 0:
            return
        self.timer = random.uniform(2.5, 5.0)
        # Elegir carta que pueda pagar
        options = [k for k in CARD_ORDER if CARDS[k]["cost"] <= horchata]
        if not options:
            return
        key = random.choice(options)
        # Spawnear en zona derecha
        x = random.randint(W // 2 + 60, W - 120)
        y = random.randint(H // 2 - 50, H // 2 + 50)
        units.append(Unit(key, 1, x, y))
        return CARDS[key]["cost"]


# ── Estado del juego ─────────────────────────────────────────────────────────
def new_game():
    return {
        "units": [],
        "particles": [],
        "projectiles": [],
        "towers": [make_tower(0), make_tower(1)],
        "horchata_p": 5.0,
        "horchata_cpu": 5.0,
        "selected": None,
        "ai": SimpleAI(),
        "winner": None,
        "time": 0.0,
    }

# ── Loop principal ───────────────────────────────────────────────────────────
def main():
    state = new_game()
    MAX_HORCHATA = 10.0
    REGEN = 1.0  # por segundo

    running = True
    while running:
        dt = clock.tick(60) / 1000.0
        mx, my = pygame.mouse.get_pos()
        positions = card_positions()

        # ── Hover de cartas ──
        hover = None
        for i, (cx, cy) in enumerate(positions):
            if cx <= mx <= cx + CARD_W and cy <= my <= cy + CARD_H:
                hover = i

        # ── Eventos ──
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_r:
                    state = new_game()
                if event.key == pygame.K_ESCAPE:
                    running = False
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if state["winner"] is None:
                    # Click en carta
                    clicked_card = None
                    for i, (cx, cy) in enumerate(positions):
                        if cx <= mx <= cx + CARD_W and cy <= my <= cy + CARD_H:
                            clicked_card = i
                    if clicked_card is not None:
                        key = CARD_ORDER[clicked_card]
                        cost = CARDS[key]["cost"]
                        if state["horchata_p"] >= cost:
                            state["selected"] = clicked_card
                    elif state["selected"] is not None:
                        # Colocar unidad en el campo (solo zona izquierda)
                        if mx < W // 2 and my < H - CARD_H - 30:
                            key = CARD_ORDER[state["selected"]]
                            cost = CARDS[key]["cost"]
                            state["units"].append(Unit(key, 0, mx, my))
                            state["horchata_p"] -= cost
                            state["selected"] = None
                            # Partículas de spawn
                            for _ in range(10):
                                state["particles"].append(
                                    Particle(mx, my, CARDS[key]["accent"], size=5)
                                )

        if state["winner"] is None:
            state["time"] += dt

            # ── Regenerar horchata ──
            state["horchata_p"] = min(MAX_HORCHATA, state["horchata_p"] + REGEN * dt)
            state["horchata_cpu"] = min(MAX_HORCHATA, state["horchata_cpu"] + REGEN * dt)

            # ── IA ──
            cost = state["ai"].update(
                dt, state["horchata_cpu"],
                state["units"], state["towers"],
                state["particles"], state["projectiles"]
            )
            if cost:
                state["horchata_cpu"] -= cost

            # ── Separar equipos ──
            team0 = [u for u in state["units"] if u.team == 0 and u.alive]
            team1 = [u for u in state["units"] if u.team == 1 and u.alive]

            # ── Actualizar unidades ──
            for u in team0:
                u.update(dt, team1, state["towers"][1],
                         state["particles"], state["projectiles"])
            for u in team1:
                u.update(dt, team0, state["towers"][0],
                         state["particles"], state["projectiles"])

            # ── Actualizar proyectiles ──
            for p in state["projectiles"]:
                p.update()
                if p.alive:
                    targets = team1 if p.owner_team == 0 else team0
                    for u in targets:
                        if u.alive and math.hypot(u.x - p.x, u.y - p.y) < u.size + 5:
                            u.hp -= p.dmg
                            u.hit_flash = 0.2
                            p.alive = False
                            for _ in range(8):
                                state["particles"].append(
                                    Particle(p.x, p.y, p.color, size=4)
                                )
                            break

            # ── Limpiar muertos ──
            state["units"] = [u for u in state["units"] if u.alive]
            state["projectiles"] = [p for p in state["projectiles"] if p.alive]

            # ── Actualizar partículas ──
            for p in state["particles"]:
                p.update(dt)
            state["particles"] = [p for p in state["particles"] if p.life > 0]

            # ── Chequear victoria ──
            for i, t in enumerate(state["towers"]):
                if t["hp"] <= 0:
                    state["winner"] = 1 - i  # gana el equipo contrario

        # ── Dibujar ──
        draw_battlefield(screen)

        # Torres
        for t in state["towers"]:
            draw_tower(screen, t)

        # Unidades
        for u in state["units"]:
            u.draw(screen)

        # Proyectiles
        for p in state["projectiles"]:
            p.draw(screen)

        # Partículas
        for p in state["particles"]:
            p.draw(screen)

        # UI panel inferior
        pygame.draw.rect(screen, C["ui_bg"], (0, H - 220, W, 220))
        pygame.draw.line(screen, C["gold"], (0, H - 220), (W, H - 220), 2)

        draw_horchata_bar(screen, state["horchata_p"])
        draw_cards(screen, state["horchata_p"], state["selected"], hover)

        # Instrucciones
        inst = F["tiny"].render(
            "1. Seleccioná una carta  2. Hacé click en tu zona (izquierda)  |  R = Reiniciar  |  ESC = Salir",
            True, C["gray"]
        )
        screen.blit(inst, (W // 2 - inst.get_width() // 2, H - 215))

        # Horchata CPU (derecha)
        cpu_lbl = F["tiny"].render(f"CPU 🍹 {state['horchata_cpu']:.1f}", True, C["horchata"])
        screen.blit(cpu_lbl, (W - 150, H - 215))

        # Tiempo
        mins = int(state["time"]) // 60
        secs = int(state["time"]) % 60
        tl = F["med"].render(f"⏱ {mins:02d}:{secs:02d}", True, C["white"])
        screen.blit(tl, (W // 2 - tl.get_width() // 2, 60))

        # Resultado
        if state["winner"] is not None:
            draw_result(screen, state["winner"])

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
