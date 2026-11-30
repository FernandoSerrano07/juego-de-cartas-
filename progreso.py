"""Progreso del jugador: copas, monedas, niveles, cántaros, misiones, eventos y récords.

Se guarda solo:
- en el navegador (localStorage), así que cada teléfono tiene su propio progreso;
- en la compu, en el archivo ~/.juego_de_cartas_progreso.json
  (o donde diga la variable de entorno JUEGO_PROGRESO; si vale "no", no se guarda).
"""
import datetime
import json
import os
import random
import sys

CLAVE_NAVEGADOR = "juego_de_cartas_progreso_v1"

# ── Desbloqueos por copas ────────────────────────────────────────────────────
ARENAS = {"potrero": 0, "santa_ana": 60, "san_salvador": 200}
DESBLOQUEO_PERSONAJES = {"cipitio": 0, "lencho": 0, "siguanaba": 0, "cadejo": 120}
PROXIMAMENTE = ["Niña Mari", "La Pupusa Loca", "Carmelo", "El Bolo del Parque", "Juan el Albañil",
                "La Llorona", "La Carreta Chillona", "El Sombrerón", "El Duende", "La Tulevieja",
                "El Tabudo", "El Justo Juez", "El Mico Brujo", "El Cadejo Blanco"]

COPAS_GANAR, COPAS_PERDER, COPAS_EMPATE = 30, 15, 5
MONEDAS_GANAR, MONEDAS_PERDER = 15, 5

# ── Niveles ──────────────────────────────────────────────────────────────────
NIVEL_MAX = 5
MEJORA = {2: (4, 50), 3: (10, 150), 4: (20, 400), 5: (40, 1000)}   # nivel nuevo: (cartas, monedas)


def multiplicador(nivel):
    """Cada nivel suma 10% de vida y daño."""
    return 1 + 0.10 * (nivel - 1)


def nivel_cpu(copas, nivel_jugador=1.0):
    """La CPU va al nivel promedio de tus personajes, y sube uno más cada 400 copas."""
    return max(1, min(NIVEL_MAX, round(nivel_jugador) + copas // 400))


# ── Cántaros ─────────────────────────────────────────────────────────────────
CANTAROS = {
    "barro": dict(nombre="Cántaro de barro", monedas=(20, 40), cartas=6, tipos=2),
    "pintado": dict(nombre="Cántaro pintado", monedas=(60, 100), cartas=15, tipos=3),
    "oro": dict(nombre="Cántaro de oro", monedas=(200, 320), cartas=40, tipos=4),
}
MAX_CANTAROS = 4

# ── Misiones del día ─────────────────────────────────────────────────────────
# (clave, texto, rango de la meta, estadística que cuenta, monedas de premio, personaje requerido)
MISIONES = [
    ("ganar", "Ganá {n} partidas", (2, 3), "victorias", 60, None),
    ("jugar_lencho", "Jugá {n} veces a Don Lencho", (6, 10), "jugadas_lencho", 40, "lencho"),
    ("jugar_cipitio", "Jugá {n} veces al Cipitío", (6, 10), "jugadas_cipitio", 40, "cipitio"),
    ("jugar_siguanaba", "Jugá {n} veces a la Siguanaba", (5, 8), "jugadas_siguanaba", 40, "siguanaba"),
    ("jugar_cadejo", "Jugá {n} veces al Cadejo Negro", (4, 6), "jugadas_cadejo", 50, "cadejo"),
    ("cegar", "Cegá a {n} enemigos con la ceniza del Cipitío", (8, 15), "cegados", 50, "cipitio"),
    ("frenar", "Frená a {n} enemigos con el fuego de la Siguanaba", (6, 10), "frenados", 50, "siguanaba"),
    ("machetazos", "Dá {n} machetazos con Don Lencho", (25, 40), "machetazos", 50, "lencho"),
    ("dano_casa", "Hacé {n} de daño a casas rivales", (1500, 3000), "dano_casa", 60, None),
    ("derribar", "Derribá a {n} personajes rivales", (15, 25), "derribados", 50, None),
]
PREMIO_TODAS = "pintado"          # cántaro por completar las 3 misiones del día

# ── Eventos de temporada (mes, día) ──────────────────────────────────────────
EVENTOS = [
    dict(clave="fin_de_ano", nombre="Fiestas de fin de año", desde=(11, 28), hasta=(1, 6),
         texto="Monedas dobles y cuetes en cada victoria", monedas_x=2, cuetes=True),
    dict(clave="difuntos", nombre="Noche de ánimas", desde=(10, 25), hasta=(11, 5),
         texto="El Cadejo y la Siguanaba pegan 20% más", potencia={"cadejo": 1.2, "siguanaba": 1.2},
         noche=True),
    dict(clave="agostinas", nombre="Fiestas agostinas", desde=(8, 1), hasta=(8, 7),
         texto="Cántaro pintado en cada victoria", cantaro="pintado"),
    dict(clave="independencia", nombre="Mes de la independencia", desde=(9, 10), hasta=(9, 16),
         texto="Copas dobles al ganar", copas_x=2),
]


def hoy():
    """Fecha local. En el navegador se le pregunta a JavaScript (Python ahí corre en UTC)."""
    if sys.platform == "emscripten":
        try:
            import platform as plataforma
            texto = str(plataforma.window.eval(
                "(()=>{const d=new Date();return d.getFullYear()+'-'+(d.getMonth()+1)+'-'+d.getDate()})()"))
            a, m, d = (int(x) for x in texto.split("-"))
            return datetime.date(a, m, d)
        except Exception:
            pass
    return datetime.date.today()


def _en_rango(fecha, desde, hasta):
    md = (fecha.month, fecha.day)
    if desde <= hasta:
        return desde <= md <= hasta
    return md >= desde or md <= hasta          # cruza fin de año


def evento_activo(fecha=None):
    fecha = fecha or hoy()
    for ev in EVENTOS:
        if _en_rango(fecha, ev["desde"], ev["hasta"]):
            return ev
    return None


def proximo_evento(fecha=None):
    """(evento, días que faltan)"""
    fecha = fecha or hoy()
    mejor = None
    for ev in EVENTOS:
        inicio = datetime.date(fecha.year, *ev["desde"])
        if inicio < fecha:
            inicio = datetime.date(fecha.year + 1, *ev["desde"])
        dias = (inicio - fecha).days
        if mejor is None or dias < mejor[1]:
            mejor = (ev, dias)
    return mejor


# ── Guardado ─────────────────────────────────────────────────────────────────
def _ruta_archivo():
    ruta = os.environ.get("JUEGO_PROGRESO")
    if ruta == "no":
        return None
    return ruta or os.path.join(os.path.expanduser("~"), ".juego_de_cartas_progreso.json")


def _leer():
    try:
        if sys.platform == "emscripten":
            import platform as plataforma
            texto = plataforma.window.localStorage.getItem(CLAVE_NAVEGADOR)
            return json.loads(str(texto)) if texto else None
        ruta = _ruta_archivo()
        if ruta and os.path.exists(ruta):
            with open(ruta, encoding="utf-8") as f:
                return json.load(f)
    except Exception as e:
        print("No se pudo leer el progreso:", e)
    return None


def _escribir(datos):
    try:
        texto = json.dumps(datos, ensure_ascii=False)
        if sys.platform == "emscripten":
            import platform as plataforma
            plataforma.window.localStorage.setItem(CLAVE_NAVEGADOR, texto)
            return
        ruta = _ruta_archivo()
        if ruta:
            with open(ruta, "w", encoding="utf-8") as f:
                f.write(texto)
    except Exception as e:
        print("No se pudo guardar el progreso:", e)


def datos_nuevos():
    return {
        "version": 1,
        "copas": 0,
        "monedas": 100,
        "personajes": {c: {"nivel": 1, "cartas": 0} for c in DESBLOQUEO_PERSONAJES},
        "cantaros": [],
        "misiones": {"fecha": "", "lista": [], "bono_cobrado": False},
        "partidas": 0,
        "victorias": 0,
        "racha": 0,
        "mejor_racha": 0,
        "record_copas": 0,
        "victorias_para_pintado": 0,
    }


class Progreso:
    def __init__(self, datos=None, guardar=True):
        base = datos_nuevos()
        if datos:
            for k, v in datos.items():
                base[k] = v
            for c in DESBLOQUEO_PERSONAJES:
                base["personajes"].setdefault(c, {"nivel": 1, "cartas": 0})
        self.d = base
        self.puede_guardar = guardar
        self.rng = random.Random()
        self.misiones_de_hoy()

    @classmethod
    def cargar(cls):
        return cls(_leer())

    def guardar(self):
        if self.puede_guardar:
            _escribir(self.d)

    # Consultas ─────────────────────────────────────────────────────────────
    @property
    def copas(self):
        return self.d["copas"]

    @property
    def monedas(self):
        return self.d["monedas"]

    def arena_abierta(self, clave):
        return self.copas >= ARENAS.get(clave, 0)

    def personaje_abierto(self, clave):
        return self.copas >= DESBLOQUEO_PERSONAJES.get(clave, 0)

    def nivel(self, clave):
        return self.d["personajes"][clave]["nivel"]

    def cartas(self, clave):
        return self.d["personajes"][clave]["cartas"]

    def costo_mejora(self, clave):
        """(cartas, monedas) para el siguiente nivel, o None si ya está al máximo."""
        n = self.nivel(clave)
        return MEJORA.get(n + 1)

    def puede_mejorar(self, clave):
        costo = self.costo_mejora(clave)
        return (costo is not None and self.personaje_abierto(clave)
                and self.cartas(clave) >= costo[0] and self.monedas >= costo[1])

    def nivel_promedio(self):
        abiertos = [c for c in DESBLOQUEO_PERSONAJES if self.personaje_abierto(c)]
        return sum(self.nivel(c) for c in abiertos) / max(1, len(abiertos))

    def mejoras_disponibles(self):
        return sum(1 for c in DESBLOQUEO_PERSONAJES if self.puede_mejorar(c))

    def misiones_listas(self):
        n = sum(1 for m in self.d["misiones"]["lista"] if m["progreso"] >= m["meta"] and not m["cobrada"])
        if self.bono_listo():
            n += 1
        return n

    def bono_listo(self):
        lista = self.d["misiones"]["lista"]
        return bool(lista) and all(m["cobrada"] for m in lista) and not self.d["misiones"]["bono_cobrado"]

    # Acciones ──────────────────────────────────────────────────────────────
    def mejorar(self, clave):
        if not self.puede_mejorar(clave):
            return False
        cartas, monedas = self.costo_mejora(clave)
        p = self.d["personajes"][clave]
        p["cartas"] -= cartas
        p["nivel"] += 1
        self.d["monedas"] -= monedas
        self.guardar()
        return True

    def misiones_de_hoy(self):
        fecha = hoy().isoformat()
        m = self.d["misiones"]
        if m["fecha"] == fecha and m["lista"]:
            return m["lista"]
        rng = random.Random(fecha)
        posibles = [x for x in MISIONES if x[5] is None or self.personaje_abierto(x[5])]
        elegidas = rng.sample(posibles, 3)
        m["fecha"] = fecha
        m["bono_cobrado"] = False
        m["lista"] = [{"clave": c, "texto": t.format(n=meta), "meta": meta, "estad": e, "premio": p,
                       "progreso": 0, "cobrada": False}
                      for c, t, rango, e, p, _ in elegidas
                      for meta in [rng.randint(*rango) if rango[1] < 100 else rng.randrange(rango[0], rango[1] + 1, 500)]]
        self.guardar()
        return m["lista"]

    def cobrar_mision(self, i):
        lista = self.misiones_de_hoy()
        if i == 3:                                   # bono por completar las 3
            if self.bono_listo():
                self.d["misiones"]["bono_cobrado"] = True
                ok = self.agregar_cantaro(PREMIO_TODAS)
                self.guardar()
                return ("cantaro", PREMIO_TODAS) if ok else ("lleno", None)
            return None
        m = lista[i]
        if m["progreso"] >= m["meta"] and not m["cobrada"]:
            m["cobrada"] = True
            self.d["monedas"] += m["premio"]
            self.guardar()
            return ("monedas", m["premio"])
        return None

    def agregar_cantaro(self, tipo):
        if len(self.d["cantaros"]) >= MAX_CANTAROS:
            return False
        self.d["cantaros"].append(tipo)
        return True

    def abrir_cantaro(self, i):
        """Abre el cántaro i y devuelve la lista de premios [(tipo, valor, cantidad), ...]."""
        if not (0 <= i < len(self.d["cantaros"])):
            return []
        tipo = self.d["cantaros"].pop(i)
        info = CANTAROS[tipo]
        ev = evento_activo()
        monedas = self.rng.randint(*info["monedas"]) * (ev.get("monedas_x", 1) if ev else 1)
        abiertos = [c for c in DESBLOQUEO_PERSONAJES if self.personaje_abierto(c)]
        elegidos = self.rng.sample(abiertos, min(info["tipos"], len(abiertos)))
        restantes = info["cartas"]
        premios = [("monedas", None, monedas)]
        for n, clave in enumerate(elegidos):
            if n == len(elegidos) - 1:
                cant = restantes
            else:
                cant = max(1, round(restantes * self.rng.uniform(0.3, 0.6)))
            restantes -= cant
            if cant > 0:
                premios.append(("cartas", clave, cant))
                self.d["personajes"][clave]["cartas"] += cant
        self.d["monedas"] += monedas
        self.guardar()
        return premios

    def registrar_partida(self, ganador, estad):
        """Suma copas, monedas, misiones y récords. Devuelve un resumen para la pantalla final."""
        ev = evento_activo()
        antes_copas = self.copas
        arenas_antes = {a for a in ARENAS if self.arena_abierta(a)}
        pers_antes = {p for p in DESBLOQUEO_PERSONAJES if self.personaje_abierto(p)}
        r = {"copas": 0, "monedas": 0, "cantaro": None, "cantaro_lleno": False,
             "arenas": [], "personajes": [], "misiones": [], "record": False, "evento": ev}
        self.d["partidas"] += 1
        if ganador == 0:
            r["copas"] = COPAS_GANAR * (ev.get("copas_x", 1) if ev else 1)
            r["monedas"] = MONEDAS_GANAR
            self.d["victorias"] += 1
            self.d["racha"] += 1
            self.d["mejor_racha"] = max(self.d["mejor_racha"], self.d["racha"])
            self.d["victorias_para_pintado"] += 1
            tipo = "barro"
            if self.d["victorias_para_pintado"] >= 4:
                tipo = "pintado"
                self.d["victorias_para_pintado"] = 0
            if ev and ev.get("cantaro"):
                tipo = ev["cantaro"]
            if self.agregar_cantaro(tipo):
                r["cantaro"] = tipo
            else:
                r["cantaro_lleno"] = True
        elif ganador == 1:
            r["copas"] = -min(COPAS_PERDER, self.copas)
            r["monedas"] = MONEDAS_PERDER
            self.d["racha"] = 0
        else:
            r["copas"] = COPAS_EMPATE
            r["monedas"] = MONEDAS_PERDER
        if ev:
            r["monedas"] *= ev.get("monedas_x", 1)
        self.d["copas"] = max(0, antes_copas + r["copas"])
        self.d["monedas"] += r["monedas"]
        if self.copas > self.d["record_copas"]:
            self.d["record_copas"] = self.copas
            r["record"] = antes_copas > 0
        # Misiones
        estad = dict(estad)
        estad["victorias"] = 1 if ganador == 0 else 0
        for m in self.misiones_de_hoy():
            if m["progreso"] >= m["meta"]:
                continue
            m["progreso"] = min(m["meta"], m["progreso"] + estad.get(m["estad"], 0))
            if m["progreso"] >= m["meta"]:
                r["misiones"].append(m["texto"])
        r["arenas"] = [a for a in ARENAS if self.arena_abierta(a) and a not in arenas_antes]
        r["personajes"] = [p for p in DESBLOQUEO_PERSONAJES if self.personaje_abierto(p) and p not in pers_antes]
        self.guardar()
        return r
