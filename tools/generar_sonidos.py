"""Genera todos los sonidos y la música del juego por síntesis (sin grabaciones
de terceros, así no hay problemas de derechos).

Uso:  python tools/generar_sonidos.py      (necesita numpy y ffmpeg)
Crea: assets/sounds/*.ogg
"""
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / "assets" / "sounds"
SR = 44100
rng = np.random.default_rng(7)


# ── Herramientas básicas ─────────────────────────────────────────────────────
def t(seg):
    return np.arange(int(SR * seg)) / SR


def ruido(seg):
    return rng.standard_normal(int(SR * seg))


def filtro(x, bajo=0.0, alto=None):
    """Deja pasar solo las frecuencias entre 'bajo' y 'alto' (Hz)."""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    m = np.ones_like(f)
    if bajo:
        m *= 1 / (1 + (bajo / np.maximum(f, 1)) ** 4)
    if alto:
        m *= 1 / (1 + (f / alto) ** 4)
    return np.fft.irfft(X * m, len(x))


def env(n, ataque=0.005, caida=0.2):
    tt = np.arange(n) / SR
    e = np.exp(-tt / caida)
    a = int(SR * ataque)
    if a > 0:
        e[:a] *= np.linspace(0, 1, a)
    return e


def tono(freq, seg, forma="seno"):
    """freq puede ser un número o un arreglo (para deslizar el tono)."""
    n = int(SR * seg)
    f = np.broadcast_to(np.asarray(freq, dtype=float), (n,))
    fase = 2 * np.pi * np.cumsum(f) / SR
    if forma == "sierra":
        return 2 * ((fase / (2 * np.pi)) % 1) - 1
    if forma == "cuadrada":
        return np.sign(np.sin(fase))
    return np.sin(fase)


def mezclar(*partes):
    n = max(len(p) for p in partes)
    out = np.zeros(n)
    for p in partes:
        out[:len(p)] += p
    return out


def pegar(base, sonido, en_seg):
    i = int(en_seg * SR)
    fin = min(len(base), i + len(sonido))
    base[i:fin] += sonido[:fin - i]


def normalizar(x, pico=0.9):
    m = np.max(np.abs(x)) or 1
    return x / m * pico


# ── Efectos ──────────────────────────────────────────────────────────────────
def carta():
    s = tono(np.linspace(880, 1320, int(SR * 0.08)), 0.08) * env(int(SR * 0.08), 0.002, 0.03)
    return mezclar(s, filtro(ruido(0.01), 3000) * 0.3)


def sin_horchata():
    a = tono(180, 0.12, "cuadrada") * env(int(SR * 0.12), 0.005, 0.08)
    out = np.zeros(int(SR * 0.3))
    pegar(out, a, 0)
    pegar(out, a * 0.8, 0.15)
    return filtro(out, 0, 1500) * 0.6


def cae():
    n = int(SR * 0.25)
    golpe = tono(np.geomspace(140, 45, n), 0.25) * env(n, 0.002, 0.08)
    polvo = filtro(ruido(0.25), 0, 900) * env(n, 0.002, 0.06) * 0.6
    return mezclar(golpe, polvo)


def machete():
    """Zumbido del machete + golpe seco contra madera (como talando)."""
    n1 = int(SR * 0.14)
    silbido = filtro(ruido(0.14), 1500, 6000) * np.linspace(0, 1, n1) ** 2 * 0.5
    n2 = int(SR * 0.3)
    tok = (tono(420, 0.3) + 0.5 * tono(690, 0.3) + 0.3 * tono(1130, 0.3)) * env(n2, 0.001, 0.05)
    astilla = filtro(ruido(0.3), 2000) * env(n2, 0.001, 0.025) * 0.8
    tronco = tono(95, 0.3) * env(n2, 0.002, 0.09) * 0.8
    out = np.zeros(int(SR * 0.45))
    pegar(out, silbido, 0)
    pegar(out, mezclar(tok, astilla, tronco), 0.13)
    return out


def zarpazo():
    def rasguno():
        n = int(SR * 0.11)
        r = filtro(ruido(0.11), 2500, 9000)
        mod = 0.6 + 0.4 * np.sin(2 * np.pi * 70 * t(0.11))
        return r * mod * env(n, 0.004, 0.04)
    out = np.zeros(int(SR * 0.35))
    pegar(out, rasguno(), 0)
    pegar(out, rasguno() * 0.85, 0.12)
    return out


def grunido():
    n = int(SR * 0.8)
    f = 72 + 8 * np.sin(2 * np.pi * 3 * t(0.8)) + rng.standard_normal(n).cumsum() * 0.02
    voz = tono(f, 0.8, "sierra")
    voz *= 0.6 + 0.4 * np.sin(2 * np.pi * 28 * t(0.8))
    rugido = filtro(ruido(0.8), 80, 700) * 0.5
    e = np.minimum(1, t(0.8) / 0.15) * np.exp(-np.maximum(0, t(0.8) - 0.45) / 0.15)
    return filtro(mezclar(voz, rugido), 0, 1400) * e


def ceniza():
    n = int(SR * 0.3)
    soplo = filtro(ruido(0.3), 300, 2500) * env(n, 0.03, 0.09)
    return soplo


def risa():
    """'Jijiji' de duende."""
    out = np.zeros(int(SR * 0.5))
    for i in range(4):
        d = 0.07
        n = int(SR * d)
        f = np.linspace(780, 1050, n) + 40 * np.sin(2 * np.pi * 30 * t(d))
        silaba = (tono(f, d) + 0.4 * tono(f * 2, d) + 0.2 * tono(f * 3, d)) * np.sin(np.pi * np.arange(n) / n)
        pegar(out, silaba * (1 - i * 0.12), i * 0.11)
    return out


def fuego():
    n = int(SR * 0.45)
    llama = filtro(ruido(0.45), 150, 1800) * env(n, 0.06, 0.15)
    chasquidos = np.zeros(n)
    for _ in range(14):
        i = rng.integers(0, n - 200)
        chasquidos[i:i + 120] += rng.standard_normal(120) * np.exp(-np.arange(120) / 20)
    return mezclar(llama, filtro(chasquidos, 2000) * 0.4)


def lamento():
    """Llanto lejano de la Siguanaba."""
    d = 1.2
    n = int(SR * d)
    f = np.linspace(560, 380, n) * (1 + 0.015 * np.sin(2 * np.pi * 6 * t(d)))
    voz = tono(f, d) + 0.25 * tono(f * 2, d) + 0.1 * tono(f * 3, d)
    e = np.minimum(1, t(d) / 0.25) * np.exp(-np.maximum(0, t(d) - 0.6) / 0.25)
    voz *= e
    eco = np.zeros(int(SR * 1.8))
    for k, retraso in enumerate((0, 0.13, 0.27, 0.41)):
        pegar(eco, voz * (0.55 ** k), retraso)
    return filtro(eco, 200, 3000)


def piedra():
    n = int(SR * 0.18)
    return mezclar(tono(np.geomspace(160, 70, n), 0.18) * env(n, 0.001, 0.05),
                   filtro(ruido(0.18), 800, 4000) * env(n, 0.001, 0.015) * 0.6)


def golpe():
    n = int(SR * 0.12)
    return mezclar(tono(np.geomspace(180, 80, n), 0.12) * env(n, 0.001, 0.04),
                   filtro(ruido(0.12), 400, 3000) * env(n, 0.001, 0.02) * 0.5)


def muere():
    n = int(SR * 0.4)
    puf = filtro(ruido(0.4), 100, 1500) * env(n, 0.01, 0.12)
    baja = tono(np.geomspace(500, 90, n), 0.4) * env(n, 0.005, 0.15) * 0.5
    return mezclar(puf, baja)


def casa_cae():
    d = 1.4
    n = int(SR * d)
    retumbo = filtro(ruido(d), 30, 300) * env(n, 0.01, 0.5)
    escombros = np.zeros(n)
    for _ in range(25):
        i = rng.integers(0, int(n * 0.7))
        k = int(rng.integers(400, 1500))
        pedazo = filtro(rng.standard_normal(k), 500, 4000) * np.exp(-np.arange(k) / (k / 5))
        pegar(escombros, pedazo * rng.uniform(0.2, 0.6), i / SR)
    return mezclar(retumbo * 1.5, escombros)


# ── Marimba (para la música y los jingles) ───────────────────────────────────
def midi(n):
    return 440 * 2 ** ((n - 69) / 12)


def marimba(nota, dur=0.5, vol=1.0):
    f = midi(nota)
    tt = t(dur)
    s = np.sin(2 * np.pi * f * tt) * np.exp(-tt / 0.32)
    s += 0.5 * np.sin(2 * np.pi * f * 2 * tt) * np.exp(-tt / 0.12)          # cuerpo
    s += 0.12 * np.sin(2 * np.pi * f * 3.93 * tt) * np.exp(-tt / 0.035)     # brillo de la tecla
    a = int(SR * 0.002)
    s[:a] *= np.linspace(0, 1, a)
    return s * vol


def bajo(nota, dur=0.5, vol=1.0):
    f = midi(nota)
    tt = t(dur)
    s = (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt)) * np.exp(-tt / 0.25)
    a = int(SR * 0.004)
    s[:a] *= np.linspace(0, 1, a)
    return s * vol


def victoria():
    out = np.zeros(int(SR * 1.6))
    for i, n in enumerate((72, 76, 79, 84)):
        pegar(out, marimba(n, 0.6), i * 0.11)
    for n in (72, 76, 79, 84):
        pegar(out, marimba(n, 1.0, 0.6), 0.55)
        pegar(out, marimba(n, 1.0, 0.4), 0.62)       # trémolo de marimba
    return out


def derrota():
    out = np.zeros(int(SR * 1.8))
    for i, n in enumerate((67, 66, 65, 64)):
        pegar(out, marimba(n, 0.8), i * 0.28)
    pegar(out, bajo(40, 1.0), 0.84)
    return out


def musica():
    """Lazo de 16 segundos tipo cumbia con marimba (120 pulsos por minuto)."""
    corchea = 0.25
    compases = 8
    dur = compases * 8 * corchea
    out = np.zeros(int(SR * (dur + 1.5)))
    melodia = [
        [76, 79, 76, 72, 74, 76, 79, None],
        [77, 81, 77, 72, 74, 77, 81, None],
        [79, 83, 79, 74, 77, 79, 83, 81],
        [79, 76, 72, None, 76, None, 72, None],
        [72, 76, 79, 84, 83, 79, 76, 79],
        [77, 72, 77, 81, 84, 81, 77, None],
        [79, 74, 77, 83, 81, 79, 77, 74],
        [72, None, 76, None, 79, 76, 72, None],
    ]
    acordes = {48: (60, 64, 67), 53: (60, 65, 69), 55: (59, 62, 67)}
    raices = [48, 53, 55, 48, 48, 53, 55, 48]
    for c in range(compases):
        raiz = raices[c]
        for p in range(8):
            ahora = (c * 8 + p) * corchea
            nota = melodia[c][p]
            if nota is not None:
                pegar(out, marimba(nota, 0.7, 0.55), ahora)
            if p in (0, 4):                                  # bajo: raíz y quinta
                pegar(out, bajo(raiz - 12 + (7 if p == 4 else 0), 0.5, 0.9), ahora)
            if p % 2 == 1:                                   # acorde a contratiempo
                for n in acordes[raiz]:
                    pegar(out, marimba(n, 0.2, 0.16), ahora)
            ch = filtro(ruido(0.06), 4000, 11000) * env(int(SR * 0.06), 0.004, 0.015)
            pegar(out, ch * (0.07 if p % 2 else 0.03), ahora)       # maraca suave
            if p in (2, 6):                                  # güiro suave
                g = filtro(ruido(0.14), 2000, 7000) * (0.6 + 0.4 * np.sin(2 * np.pi * 38 * t(0.14)))
                pegar(out, g * np.linspace(0.25, 0.02, len(g)) * 0.25, ahora)
    # Un poco de "sala" (reverberación) para que suene más llena y menos seca
    n_ir = int(SR * 0.7)
    ir = rng.standard_normal(n_ir) * np.exp(-np.arange(n_ir) / (SR * 0.15))
    ir = filtro(ir, 200, 5000)
    ir /= np.sqrt(np.sum(ir ** 2))
    largo = len(out) + n_ir
    tam = 1 << (largo - 1).bit_length()
    sala = np.fft.irfft(np.fft.rfft(out, tam) * np.fft.rfft(ir, tam), tam)[:len(out)]
    out = filtro(out + sala * 0.25, 40, 9000)
    # Lo que se pasa del final vuelve al inicio, para que el lazo no tenga cortes
    n = int(SR * dur)
    cola = out[n:]
    out = out[:n]
    out[:len(cola)] += cola
    return out


def cuete():
    """Silbido que sube y ¡pum!"""
    d1 = 0.35
    n1 = int(SR * d1)
    silbido = tono(np.linspace(900, 2200, n1), d1) * np.linspace(0.1, 0.35, n1)
    n2 = int(SR * 0.7)
    pum = filtro(ruido(0.7), 60, 3000) * env(n2, 0.002, 0.12)
    chisporroteo = np.zeros(n2)
    for _ in range(30):
        i = rng.integers(int(SR * 0.05), n2 - 300)
        chisporroteo[i:i + 200] += rng.standard_normal(200) * np.exp(-np.arange(200) / 30) * 0.4
    out = np.zeros(int(SR * 1.1))
    pegar(out, silbido, 0)
    pegar(out, pum + filtro(chisporroteo, 3000), d1)
    return out


def romper():
    """Cántaro de barro que se quiebra."""
    n = int(SR * 0.5)
    golpe = tono(np.geomspace(300, 120, n), 0.5) * env(n, 0.001, 0.05)
    pedazos = np.zeros(n)
    for _ in range(18):
        i = int(rng.integers(0, n // 2))
        k = int(rng.integers(300, 1200))
        f = rng.uniform(900, 2500)
        trozo = np.sin(2 * np.pi * f * np.arange(k) / SR) * np.exp(-np.arange(k) / (k / 6))
        pegar(pedazos, trozo * rng.uniform(0.15, 0.4), i / SR)
    return mezclar(golpe, filtro(ruido(0.5), 1500, 8000) * env(n, 0.001, 0.08) * 0.6, pedazos)


def premio():
    out = np.zeros(int(SR * 0.9))
    for i, nota in enumerate((84, 88, 91, 96)):
        pegar(out, marimba(nota, 0.6, 0.6), i * 0.06)
    return out


def copas():
    out = np.zeros(int(SR * 0.7))
    for i, nota in enumerate((79, 84)):
        pegar(out, marimba(nota, 0.6, 0.8), i * 0.1)
    return out


SONIDOS = {
    "carta": carta, "sin_horchata": sin_horchata, "cae": cae, "machete": machete,
    "zarpazo": zarpazo, "grunido": grunido, "ceniza": ceniza, "risa": risa, "fuego": fuego,
    "lamento": lamento, "piedra": piedra, "golpe": golpe, "muere": muere, "casa_cae": casa_cae,
    "victoria": victoria, "derrota": derrota, "cuete": cuete, "romper": romper, "premio": premio,
    "copas": copas, "musica": musica,
}


def guardar(nombre, x, carpeta_tmp):
    x = normalizar(x, 0.8 if nombre == "musica" else 0.9)
    pcm = (x * 32767).astype(np.int16)
    wav = carpeta_tmp / f"{nombre}.wav"
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    destino = SALIDA / f"{nombre}.ogg"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-c:a", "libvorbis",
                    "-q:a", "6", str(destino)], check=True)
    # pygbag recomprime los .ogg al armar la versión web (y bajan de calidad), salvo que
    # ya exista "<nombre>-pygbag.ogg": en ese caso usa esa copia tal cual.
    copia = SALIDA / f"{nombre}-pygbag.ogg"
    copia.write_bytes(destino.read_bytes())
    return destino


def main():
    SALIDA.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for nombre, fn in SONIDOS.items():
            destino = guardar(nombre, fn(), Path(tmp))
            print(f"{nombre:13s} {destino.stat().st_size // 1024:4d} KB")


if __name__ == "__main__":
    main()
