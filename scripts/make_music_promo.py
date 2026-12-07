#!/usr/bin/env python3
"""Синтез энергичного трека под структуру промо. usage: make_music_promo.py <проект>
Читает projects/<p>/shots.json (bpm, music.sections, overlays) и пишет projects/<p>/stems/{music,sfx}.wav и mix.wav.
Всё синтезируется (без авторских прав). Переходы без шума: тональные свайпы и «металлические» удары."""
import json, pathlib, sys, wave
import numpy as np
SR = 48000
root = pathlib.Path(__file__).resolve().parent.parent
d = root / "projects" / sys.argv[1]; cfg = json.load(open(d / "shots.json")); BPM = cfg["bpm"]
BEAT = 60 / BPM; TOTAL_BEATS = max(s["e"] for s in cfg["music"]["sections"]); DUR = TOTAL_BEATS * BEAT
N = int((DUR + 0.5) * SR); rng = np.random.default_rng(11)
bt = lambda k: k * BEAT
tt = lambda n: np.arange(n) / SR
f = lambda m: 440 * 2 ** ((m - 69) / 12)

def put(buf, x, t, g=1.0):
    i = int(round(t * SR))
    if i >= len(buf) or i + len(x) <= 0: return
    if i < 0: x = x[-i:]; i = 0
    n = min(len(x), len(buf) - i); buf[i:i + n] += x[:n] * g
def lp(x, cut):
    c = np.broadcast_to(np.asarray(cut, dtype=np.float64), x.shape); y = np.empty_like(x); s = 0.0
    for i in range(len(x)):
        a = 1 - np.exp(-2 * np.pi * c[i] / SR); s += a * (x[i] - s); y[i] = s
    return y
hp = lambda x, c: x - lp(x, c)
env = lambda n, a=.003, dec=.2: np.minimum(tt(n) / a, 1) * np.exp(-tt(n) / dec)

# ---- инструменты (предрасчёт) ----
def kick():
    n = int(.30 * SR); t = tt(n); ph = np.cumsum(46 + 120 * np.exp(-t * 30)) / SR
    return (np.sin(2 * np.pi * ph) * np.exp(-t * 9) + 0.25 * np.sin(2 * np.pi * ph * 2) * np.exp(-t * 25)).astype(np.float32)
def clap():
    n = int(.20 * SR); t = tt(n); x = hp(rng.standard_normal(n), 1200)
    e = sum((t > k) * np.exp(-np.clip(t - k, 0, None) * 30) for k in (0, .011, .022)) * 0.6
    return (x * e * 0.5).astype(np.float32)
def hat(op=False):
    n = int((.14 if op else .04) * SR); return (hp(rng.standard_normal(n), 7000) * np.exp(-tt(n) * (16 if op else 90))).astype(np.float32)
def saw(m, L, cut=2600, dec=.18, det=.006):
    n = int(L * SR); t = tt(n); fr = f(m)
    x = sum(2 * ((fr * (1 + k) * t) % 1) - 1 for k in (0, det, -det)) / 3
    return (lp(x.astype(np.float64), cut * np.exp(-t * 6) + 500) * np.minimum(t / .004, 1) * np.exp(-t / dec)).astype(np.float32)
def bass(m, L):
    n = int(L * SR); t = tt(n); x = np.sin(2 * np.pi * f(m) * t) + 0.4 * np.sin(4 * np.pi * f(m) * t) + 0.15 * np.sin(6 * np.pi * f(m) * t)
    return (x * np.minimum(t / .004, 1) * np.exp(-t * 3.5)).astype(np.float32)
def pad(ms, L):
    n = int(L * SR); t = tt(n); x = sum(np.sin(2 * np.pi * f(m) * t) + 0.5 * np.sin(2 * np.pi * f(m) * 1.005 * t) for m in ms) / len(ms)
    return (x * np.minimum(t / .3, 1) * np.minimum((L - t) / .3, 1).clip(0, 1)).astype(np.float32)
def stab(ms, L=.22):
    n = int(L * SR); t = tt(n); x = sum(2 * ((f(m) * t) % 1) - 1 for m in ms) / len(ms)
    return (lp(x.astype(np.float64), 3200) * env(n, .002, .09)).astype(np.float32)
def boom():
    n = int(.9 * SR); t = tt(n); ph = np.cumsum(55 + 90 * np.exp(-t * 14)) / SR
    return (np.sin(2 * np.pi * ph) * np.exp(-t * 3.2)).astype(np.float32)
def metal(L=1.0):                                    # «тарелка» без шума: неточные гармоники
    n = int(L * SR); t = tt(n); x = sum(np.sin(2 * np.pi * fr * t + k) * np.exp(-t * dc) for k, (fr, dc) in enumerate([(2130, 7), (3070, 6), (4410, 5), (5530, 6), (7240, 8), (9100, 10)]))
    return (x * env(n, .001, 1) * 0.18).astype(np.float32)
def clink():
    n = int(.9 * SR); t = tt(n); return ((np.sin(2 * np.pi * 3136 * t) + .7 * np.sin(2 * np.pi * 4186 * t) + .5 * np.sin(2 * np.pi * 5588 * t)) * env(n, .001, .16) * 0.5).astype(np.float32)
def pop():
    n = int(.16 * SR); t = tt(n); return (np.sin(2 * np.pi * np.cumsum(220 + 640 * np.exp(-t * 38)) / SR) * np.exp(-t * 24)).astype(np.float32)
def riser(L):                                          # тональный нарастающий свайп
    n = int(L * SR); t = tt(n); fr = 260 * 2 ** (t / L * 3.3)
    ph = np.cumsum(fr) / SR; return ((np.sin(2 * np.pi * ph) + 0.4 * np.sin(4 * np.pi * ph)) * (t / L) ** 2 * 0.5).astype(np.float32)

K, C, H, HO = kick(), clap(), hat(), hat(True)
chords = [(57, [57, 60, 64], 45), (53, [53, 57, 60], 41), (48, [48, 52, 55], 36), (55, [55, 59, 62], 43)]   # Am F C G
if cfg["music"].get("chords"): chords = [(c[0], c[1], c[2]) for c in cfg["music"]["chords"]]   # своя прогрессия: [[корень, [трезвучие], бас], ...]
music = np.zeros(N, np.float32); duck_t = []; sfx = np.zeros(N, np.float32)
cache = {}
def cached(key, fn): 
    if key not in cache: cache[key] = fn()
    return cache[key]

for sec in cfg["music"]["sections"]:
    k, b0, b1 = sec["k"], sec["b"], sec["e"]
    for b in range(b0, b1):
        t0 = bt(b); bar = b // 4; root_, tri, bassn = chords[bar % 4]; q = b % 4
        drums = k in ("hook", "drop", "mid", "drop2")
        if drums:
            put(music, K, t0, 0.95); duck_t.append(t0)
            if q in (1, 3) and k != "hook": put(music, C, t0, 0.5)
            put(music, HO if q == 3 else H, t0 + BEAT / 2, 0.14)
            if k in ("drop", "drop2"):
                for s in (1, 3): put(music, H, t0 + s * BEAT / 4, 0.07)
        if k == "groove":                                # лёгкий грув под голос: мягкая бочка, клэп, хэты, бас на оффбит, пэд и плаки
            put(music, K, t0, 0.6); duck_t.append(t0)
            if q in (1, 3): put(music, C, t0, 0.2)
            put(music, HO if q == 3 else H, t0 + BEAT / 2, 0.09)
            for s_ in (1, 3): put(music, H, t0 + s_ * BEAT / 4, 0.045)
            put(music, cached(("b", bassn), lambda: bass(bassn, BEAT * .45)), t0 + BEAT / 2, 0.5)
            if q == 0: put(music, cached(("p", bar % 4), lambda: pad([m + 12 for m in tri], BEAT * 4)), t0, 0.17)
            for s_ in range(2):
                m = tri[[0, 2][s_]] + 12; put(music, cached(("s", m), lambda: saw(m, .14, 1800)), t0 + s_ * BEAT / 2 + BEAT / 4, 0.1)
        if k == "bed":                                  # тихая подложка под речь: пэд и редкий хэт
            if q == 0: put(music, cached(("p", bar % 4), lambda: pad([m + 12 for m in tri], BEAT * 4)), t0, 0.30)
            put(music, H, t0 + BEAT / 2, 0.06)
        if k in ("hook", "drop", "mid", "drop2", "outro"):
            put(music, cached(("b", bassn), lambda: bass(bassn, BEAT * .45)), t0 + BEAT / 2, 0.55)
            if k in ("drop", "drop2") and q == 3: put(music, cached(("b", bassn + 12), lambda: bass(bassn + 12, BEAT * .25)), t0 + BEAT * .75, 0.35)
        if q == 0 and k in ("break", "mid", "outro", "riser", "drop", "drop2", "hook"):
            put(music, cached(("p", bar % 4), lambda: pad([m + 12 for m in tri], BEAT * 4)), t0, 0.16 if k != "break" else 0.24)
        if k in ("drop", "drop2"):                      # ведущий синт: арпеджио по 16-м
            hi = 12 if k == "drop2" else 0
            for s in range(4):
                m = tri[[0, 2, 1, 2][ (b * 4 + s) % 4]] + 12 + hi + (12 if s == 3 and q == 3 else 0)
                put(music, cached(("s", m), lambda: saw(m, .16)), t0 + s * BEAT / 4, 0.22 if s % 2 == 0 else 0.14)
            if q == 0: put(music, cached(("st", bar % 4, hi), lambda: stab([m + 12 + hi for m in tri])), t0, 0.3)
        if k == "mid":                                  # середина: пилы-плаки вместо арпеджио, ведущий вступает с 52-го бита
            for s in range(2):
                put(music, cached(("s", tri[s] + 24), lambda: saw(tri[s] + 24, .25, 2200)), t0 + s * BEAT, 0.18)
            if b >= 52:
                for s in range(4):
                    m = tri[[0, 2, 1, 2][s]] + 12; put(music, cached(("s", m), lambda: saw(m, .16)), t0 + s * BEAT / 4, 0.18)
        if k == "break":
            put(music, H, t0 + BEAT / 2, 0.08)
            if b >= 10:                                  # накат хлопков перед дропом
                for s in range(4): put(music, C, t0 + s * BEAT / 4, 0.1 + 0.08 * (b - 10) + 0.04 * s)
        if k == "riser":
            for s in range(4): put(music, C, t0 + s * BEAT / 4, 0.12 + 0.05 * (b - 60) + 0.035 * s)
            if q in (0, 2): put(music, K, t0, 0.8); duck_t.append(t0)
        if k == "outro" and q == 0: put(music, cached(("st", bar % 4, 0), lambda: stab([m + 12 for m in tri], .8)), t0, 0.3)

# SFX: либо события из shots.json (music.sfx), либо зашитая раскладка промо Show Bar
if cfg["music"].get("sfx") is not None:
    mk = {"riser": lambda e: riser(bt(e.get("len", 4))), "boom": lambda e: boom(), "metal": lambda e: metal(e.get("len", 1.2)), "pop": lambda e: pop(), "clink": lambda e: clink()}
    for e in cfg["music"]["sfx"]: put(sfx, mk[e["t"]](e), bt(e["beat"]) + e.get("dt", 0), e.get("g", 0.6))
else:
    put(sfx, riser(bt(8)), bt(4), 0.32)            # под лого -> дроп
    put(sfx, riser(bt(4)), bt(60), 0.34)           # перед кульминацией
    for b in (12, 64): put(sfx, boom(), bt(b), 0.9); put(sfx, metal(1.1), bt(b), 0.7)
    put(sfx, boom(), bt(72), 0.9); put(sfx, metal(1.4), bt(72), 0.8)
    put(sfx, clink(), bt(4) + 0.05, 0.7); put(sfx, clink(), bt(72) + bt(1), 0.55)
    for s in cfg["shots"]:
        if s.get("sfx") == "hit" and s["beat"] not in (12, 64): put(sfx, boom(), bt(s["beat"]), 0.55)
    for kz in cfg["overlays"]["kinetic"]: put(sfx, pop(), bt(kz["beat"]) + 0.05, 0.6)
    put(sfx, pop(), bt(44) + 0.05, 0.6)
    for k in (0, 1, 2, 3): put(sfx, boom(), bt(k), 0.18)    # хук: акцент на каждую долю

# сайдчейн-«дыхание» под бочку
gain = np.ones(N, np.float32)
for t0 in duck_t:
    i = int(t0 * SR); m = min(int(.22 * SR), N - i)
    if m > 0: gain[i:i + m] = np.minimum(gain[i:i + m], 1 - 0.62 * np.exp(-tt(m) / .09))
# кик не приглушаем: пересоздаём его поверх
kick_layer = np.zeros(N, np.float32)
for t0 in duck_t: put(kick_layer, K, t0, 0.95)
music = (music - kick_layer) * gain + kick_layer
music = np.tanh(music * 1.25); music /= max(np.abs(music).max(), 1e-6); music *= 0.8
fo = int(1.2 * SR); music[-fo:] *= np.linspace(1, 0, fo) ** 1.5
sfx = np.tanh(sfx * 0.9)

def save(p, x, ch=1):
    with wave.open(str(p), "wb") as o:
        o.setnchannels(ch); o.setsampwidth(2); o.setframerate(SR); o.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())
(d / "stems").mkdir(exist_ok=True)
save(d / "stems/music.wav", music); save(d / "stems/sfx.wav", sfx)
mix = np.tanh((music * 0.9 + sfx * 0.8)); mix = np.stack([mix, mix], 1).reshape(-1)
save(d / "mix.wav", mix, 2); print(f"mix.wav {N/SR:.2f} с, {BPM} BPM, {TOTAL_BEATS} долей")
