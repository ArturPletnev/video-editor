#!/usr/bin/env python3
"""Трек «рабочий день: склад → дорога → бар» (Gm, 118 BPM, свой seed) (melodic house, Fm, тёплое электропиано, пружинящий бас, плак-лид с эхо).
usage: make_music_night.py <проект>. Читает projects/<p>/shots.json (bpm, shots[].beat/tr/big, end.beat) и пишет stems/{music,sfx}.wav и mix.wav.
Звучит иначе, чем make_music_promo.py (там EDM-пилы Am F C G): другой темп, лад, тембры, ритм. Переходы без шума: тональные свайпы."""
import json, pathlib, sys, wave
import numpy as np
SR = 48000
root = pathlib.Path(__file__).resolve().parent.parent
d = root / "projects" / sys.argv[1]; cfg = json.load(open(d / "shots.json")); BPM = cfg["bpm"]
BEAT = 60 / BPM; TOTAL = cfg["end"]["beat"] + cfg["end"]["n"]; DUR = TOTAL * BEAT
N = int((DUR + 0.6) * SR); rng = np.random.default_rng(21)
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

def kick():
    n = int(.34 * SR); t = tt(n); ph = np.cumsum(44 + 110 * np.exp(-t * 26)) / SR
    return (np.sin(2 * np.pi * ph) * np.exp(-t * 8) + 0.15 * np.sin(2 * np.pi * ph * 2) * np.exp(-t * 30)).astype(np.float32)
def clap():
    n = int(.26 * SR); t = tt(n); x = hp(rng.standard_normal(n), 1400)
    e = sum((t > k) * np.exp(-np.clip(t - k, 0, None) * 26) for k in (0, .010, .021)) * 0.6 + 0.25 * np.exp(-t * 14)
    return (x * e * 0.45).astype(np.float32)
def hat(op=False):
    n = int((.16 if op else .045) * SR); return (hp(rng.standard_normal(n), 7500) * np.exp(-tt(n) * (14 if op else 85))).astype(np.float32)
def shaker():
    n = int(.07 * SR); t = tt(n); return (hp(rng.standard_normal(n), 5000) * np.sin(np.pi * np.minimum(t / .07, 1)) ** 2).astype(np.float32)
def rhodes(m, L=.9, vel=1.0):                         # FM-электропиано: тёплый колокольчик с затуханием
    n = int(L * SR); t = tt(n); fr = f(m); I = 1.6 * vel * np.exp(-t * 4.5)
    x = np.sin(2 * np.pi * fr * t + I * np.sin(2 * np.pi * fr * t)) + 0.25 * np.sin(2 * np.pi * fr * 14 * t) * np.exp(-t * 40) * 0.4
    return (x * env(n, .002, .55) * (0.9 + 0.1 * np.sin(2 * np.pi * 5 * t))).astype(np.float32)
def bass(m, L=.3):
    n = int(L * SR); t = tt(n); fr = f(m)
    saw = 2 * ((fr * t) % 1) - 1
    x = np.sin(2 * np.pi * fr * t) + 0.5 * lp(saw.astype(np.float64), 380 * np.exp(-t * 9) + 140)
    return (x * np.minimum(t / .004, 1) * np.exp(-t * 4.2)).astype(np.float32)
def pad(ms, L):
    n = int(L * SR); t = tt(n)
    x = sum(np.sin(2 * np.pi * f(m) * t) + 0.6 * np.sin(2 * np.pi * f(m) * 1.004 * t + 1) + 0.25 * np.sin(2 * np.pi * f(m) * 2 * t) for m in ms) / len(ms)
    return (x * np.minimum(t / .6, 1) * np.clip((L - t) / .5, 0, 1)).astype(np.float32)
def pluck(m, L=.5):                                   # лид: яркий плак-колокол
    n = int(L * SR); t = tt(n); fr = f(m)
    x = np.sin(2 * np.pi * fr * t) + 0.5 * np.sin(2 * np.pi * fr * 2.003 * t) * np.exp(-t * 9) + 0.3 * np.sin(2 * np.pi * fr * 3.01 * t) * np.exp(-t * 14)
    return (x * env(n, .002, .16)).astype(np.float32)
def boom():
    n = int(1.0 * SR); t = tt(n); ph = np.cumsum(52 + 80 * np.exp(-t * 12)) / SR
    return (np.sin(2 * np.pi * ph) * np.exp(-t * 3.0)).astype(np.float32)
def clink():
    n = int(1.0 * SR); t = tt(n); return ((np.sin(2 * np.pi * 3136 * t) + .7 * np.sin(2 * np.pi * 4186 * t) + .5 * np.sin(2 * np.pi * 5588 * t)) * env(n, .001, .18) * 0.5).astype(np.float32)
def swish(L, up=True, hi=2600, lo=260):                # тональный свайп-«вжух» без шума
    n = int(L * SR); t = tt(n) / L; fr = lo * (hi / lo) ** (t if up else 1 - t)
    ph = np.cumsum(fr) / SR; return ((np.sin(2 * np.pi * ph) + 0.3 * np.sin(4 * np.pi * ph)) * np.sin(np.pi * t) ** 2 * 0.5).astype(np.float32)
def riser(L):
    n = int(L * SR); t = tt(n); fr = 200 * 2 ** (t / L * 3.6); ph = np.cumsum(fr) / SR
    return ((np.sin(2 * np.pi * ph) + 0.4 * np.sin(4 * np.pi * ph)) * (t / L) ** 2 * 0.45).astype(np.float32)

K, C, H, HO, SH = kick(), clap(), hat(), hat(True), shaker()
# Fm - Db - Ab - Eb: (бас, аккорд)
chords = [(41, [56, 60, 65, 68]), (37, [53, 56, 61, 65]), (44, [56, 60, 63, 67]), (39, [55, 58, 63, 67])]
lead_notes = [[77, 80, 84, 80], [77, 73, 80, 77], [75, 80, 84, 87], [79, 82, 87, 82]]   # по тактам, 8-е
chords = [(r + 2, [n + 2 for n in c]) for r, c in chords]; lead_notes = [[n + 2 for n in b] for b in lead_notes]   # Gm вместо Fm
music = np.zeros(N, np.float32); lead = np.zeros(N, np.float32); sfx = np.zeros(N, np.float32); duck = []
cache = {}
def cached(k, fn):
    if k not in cache: cache[k] = fn()
    return cache[k]
B_ROAD, B_VEN, B_OPEN, B_END = 4, 18, 32, cfg["end"]["beat"]
for b in range(TOTAL):
    t0 = bt(b); bar = b // 4; q = b % 4; root_, tri = chords[bar % 4]
    sec = "intro" if b < B_ROAD else "road" if b < B_VEN else "ven" if b < B_OPEN else "open" if b < B_END else "end"
    # аккорды электропиано: синкопа 0 / 1.5 / 2.5 (громче в open)
    if sec != "intro" or q >= 2:
        gv = {"intro": .12, "road": .20, "ven": .24, "open": .28, "end": .22}[sec]
        pat = [0.0, 1.5, 2.5] if sec in ("road", "end") else [0.0, 0.75, 1.5, 2.5, 3.25]
        if q == 0:
            for off in pat:
                for j, m in enumerate(tri):
                    put(music, cached(("r", m, round(off, 2)), lambda m=m, off=off: rhodes(m, 1.0, 0.9 if off == 0 else 0.6)), t0 + off * BEAT + j * 0.008, gv * (1 if off == 0 else .75))
    if q == 0 and sec != "end" or (q == 0 and b == B_END):
        put(music, cached(("p", bar % 4), lambda: pad([m - 12 for m in tri[:3]], BEAT * 4)), t0, {"intro": .20, "road": .20, "ven": .22, "open": .18, "end": .24}[sec])
    # бас
    if sec in ("road", "ven", "open", "end"):
        gb = {"road": .38, "ven": .50, "open": .62, "end": .35}[sec]
        for off in ([0, 1.5, 2.75] if sec in ("road", "end") else [0, .5, 1.5, 2, 2.75, 3.5]):
            if b + off / 4 >= B_END + 1 and sec == "end" and off: continue
            put(music, cached(("b", root_, off in (.5, 2.75)), lambda: bass(root_ + (12 if off in (.5, 2.75) else 0), BEAT * .42)), t0 + off * BEAT, gb)
    # ударные
    if sec in ("road", "ven", "open"):
        if sec == "road":
            if q in (0, 2): put(music, K, t0, .55); duck.append(t0)
            put(music, SH, t0 + BEAT / 2, .12)
        else:
            put(music, K, t0, .95 if sec == "open" else .8); duck.append(t0)
            if q in (1, 3) and (sec == "open" or b >= 24): put(music, C, t0, .5)
            put(music, HO if q % 2 == 1 else H, t0 + BEAT / 2, .16 if sec == "open" else .11)
            for s_ in (1, 3): put(music, H, t0 + s_ * BEAT / 4, .06)
    if sec == "end" and q == 0 and b == B_END: put(music, K, t0, .8)
    # накат хлопков перед открытием
    if 30 <= b < B_OPEN:
        for s_ in range(4): put(music, C, t0 + s_ * BEAT / 4, .12 + .06 * (b - 30) * 2 + .05 * s_)
    # лид с эхо-хвостом в open
    if sec == "open":
        for s_ in range(2):
            idx = (q * 2 + s_)
            m = lead_notes[bar % 4][idx % 4]
            put(lead, cached(("l", m), lambda m=m: pluck(m, .5)), t0 + s_ * BEAT / 2 + (0.02 if s_ else 0), .26 if s_ == 0 else .2)
# эхо лида (3/8 доли ×…): три отскока
echo = lead.copy()
for k, g in enumerate((.42, .24, .12), 1):
    sh = int(BEAT * .75 * k * SR); echo[sh:] += lead[:-sh] * g
music += echo * 1.0

# SFX: по переходам
sw = {"whipL": (.26, True), "whipR": (.26, False), "whipU": (.26, True), "zoom": (.34, False), "slide": (.24, True), "spin": (.3, True)}
for s in cfg["shots"]:
    t = bt(s["beat"]) - 0.10; tr = s.get("tr", "flash")
    if tr in sw: put(sfx, swish(sw[tr][0], sw[tr][1]), t, .55)
    else: put(sfx, clink(), t + .08, .45); put(sfx, swish(.18, True, 3200, 800), t, .3)
    if s.get("big"): put(sfx, boom(), bt(s["beat"]), .8)
put(sfx, riser(bt(4)), bt(B_OPEN - 4), .5); put(sfx, boom(), bt(B_OPEN), .9)
put(sfx, riser(bt(2)), bt(B_ROAD - 2), .3); put(sfx, clink(), bt(2), .7); put(sfx, clink(), bt(B_ROAD) + .02, .5)
put(sfx, boom(), bt(B_END), .8); put(sfx, clink(), bt(B_END) + .05, .6)

gain = np.ones(N, np.float32)
for t0 in duck:
    i = int(t0 * SR); m = min(int(.24 * SR), N - i)
    if m > 0: gain[i:i + m] = np.minimum(gain[i:i + m], 1 - 0.55 * np.exp(-tt(m) / .1))
kl = np.zeros(N, np.float32)
for t0 in duck: put(kl, K, t0, .95)
music = (music - kl) * gain + kl
music = np.tanh(music * 1.2); music /= max(np.abs(music).max(), 1e-6); music *= 0.8
fo = int(1.6 * SR); music[-fo:] *= np.linspace(1, 0, fo) ** 1.5
sfx = np.tanh(sfx * 0.9)

def save(p, x, ch=1):
    with wave.open(str(p), "wb") as o:
        o.setnchannels(ch); o.setsampwidth(2); o.setframerate(SR); o.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())
(d / "stems").mkdir(exist_ok=True)
save(d / "stems/music.wav", music); save(d / "stems/sfx.wav", sfx)
mix = np.tanh(music * 0.9 + sfx * 0.7); save(d / "mix.wav", np.stack([mix, mix], 1).reshape(-1), 2)
print(f"mix.wav {N/SR:.2f} с, {BPM} BPM, {TOTAL} долей")
