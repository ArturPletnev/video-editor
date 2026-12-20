#!/usr/bin/env python3
"""Современный ритмичный трек для риилса (124 BPM, Dm-Bb-Gm-A, четыре четверти, суперсо-стабы, пружинящий бас, плак-арпеджио).
usage: make_music_reel.py <beats_total> <out.wav> <json-список битов склеек>  — склейки получают тональные удары «том» (не шипение).
Структура по долям: интро 0-4 (пэд+райзер), A 4-24 (кик, хэт, бас), дроп 24-40 (всё), брейк 40-44, финал-дроп 44-54, хвост 54-.."""
import json, sys, wave
import numpy as np
SR = 48000; BPM = 124; B = 60 / BPM
TOT = int(sys.argv[1]); cuts = json.loads(sys.argv[3]); N = int((TOT * B + .5) * SR)
rng = np.random.default_rng(33); tt = lambda n: np.arange(n) / SR; f = lambda m: 440 * 2 ** ((m - 69) / 12)
def put(b, x, t, g=1.):
    i = int(round(t * SR))
    if i >= len(b) or i + len(x) <= 0: return
    if i < 0: x = x[-i:]; i = 0
    n = min(len(x), len(b) - i); b[i:i + n] += x[:n] * g
def lp(x, c):
    a = 1 - np.exp(-2 * np.pi * np.broadcast_to(np.asarray(c, dtype=np.float64), x.shape) / SR); y = np.empty_like(x); s = 0.
    for i in range(len(x)): s += a[i] * (x[i] - s); y[i] = s
    return y
hp = lambda x, c: x - lp(x, c)
def kick():
    n = int(.36 * SR); t = tt(n); ph = np.cumsum(48 + 130 * np.exp(-t * 30)) / SR
    return (np.tanh(1.6 * np.sin(2 * np.pi * ph)) * np.exp(-t * 7.5)).astype(np.float32)
def clap():
    n = int(.28 * SR); t = tt(n); x = hp(rng.standard_normal(n), 1300)
    e = sum((t > k) * np.exp(-np.clip(t - k, 0, None) * 28) for k in (0, .011, .022)) * .55 + .3 * np.exp(-t * 12)
    return (x * e * .5).astype(np.float32)
def hat(op=False):
    n = int((.2 if op else .05) * SR); return (hp(rng.standard_normal(n), 7000) * np.exp(-tt(n) * (12 if op else 90))).astype(np.float32)
def bass(m, L):
    n = int(L * SR); t = tt(n); fr = f(m); saw = 2 * ((fr * t) % 1) - 1
    x = np.sin(2 * np.pi * fr * t) + .45 * lp(saw, 420)
    return (x * np.minimum(t / .004, 1) * np.clip((L - t) / .03, 0, 1)).astype(np.float32)
def stab(ms, L=.32):
    n = int(L * SR); t = tt(n); x = 0
    for m in ms:
        for d in (-.012, 0, .012):
            fr = f(m) * 2 ** (d); x = x + (2 * ((fr * t) % 1) - 1)
    x = lp(x / (3 * len(ms)), 1500 + 3500 * np.exp(-t * 12))
    return (x * np.minimum(t / .003, 1) * np.exp(-t * 9)).astype(np.float32)
def pluck(m, L=.3):
    n = int(L * SR); t = tt(n); fr = f(m)
    return ((np.sin(2 * np.pi * fr * t) + .5 * np.sin(4 * np.pi * fr * 1.004 * t) * np.exp(-t * 10) + .25 * np.sin(6 * np.pi * fr * t) * np.exp(-t * 16)) * np.minimum(t / .002, 1) * np.exp(-t * 11)).astype(np.float32)
def pad(ms, L):
    n = int(L * SR); t = tt(n); x = sum(np.sin(2 * np.pi * f(m) * t) + .5 * np.sin(2 * np.pi * f(m) * 1.004 * t + 1) for m in ms) / len(ms)
    return (x * np.minimum(t / .5, 1) * np.clip((L - t) / .4, 0, 1)).astype(np.float32)
def tom(fr):
    n = int(.32 * SR); t = tt(n); ph = np.cumsum(fr * (1 + .7 * np.exp(-t * 18))) / SR
    return ((np.sin(2 * np.pi * ph) * np.exp(-t * 14) + .35 * np.sin(2 * np.pi * 2800 * t) * np.exp(-t * 400))).astype(np.float32)
def riser(L):
    n = int(L * SR); t = tt(n); fr = 180 * 2 ** (t / L * 3.8); ph = np.cumsum(fr) / SR
    return ((np.sin(2 * np.pi * ph) + .4 * np.sin(4 * np.pi * ph)) * (t / L) ** 2 * .5).astype(np.float32)
def boom():
    n = int(1.2 * SR); t = tt(n); ph = np.cumsum(50 + 70 * np.exp(-t * 10)) / SR
    return (np.sin(2 * np.pi * ph) * np.exp(-t * 2.6)).astype(np.float32)
K, C, H, HO = kick(), clap(), hat(), hat(True)
chords = [(38, [62, 65, 69, 72]), (34, [58, 62, 65, 69]), (31, [55, 58, 62, 67]), (33, [57, 61, 64, 69])]
arp = [[74, 77, 81, 77, 74, 77, 81, 86], [74, 77, 82, 77, 74, 77, 82, 86], [70, 74, 79, 74, 70, 74, 79, 82], [73, 76, 81, 76, 73, 76, 81, 85]]
mus = np.zeros(N, np.float32); drm = np.zeros(N, np.float32); duck = []
def sec(b): return "intro" if b < 4 else "A" if b < 24 else "drop" if b < 40 else "brk" if b < 44 else "fin" if b < 54 else "end"
for b in range(TOT):
    t0 = b * B; q = b % 4; bar = b // 4; r, tri = chords[bar % 4]; s = sec(b)
    if s in ("intro", "brk", "end"):
        if q == 0: put(mus, pad([m - 12 for m in tri[:3]], 4 * B + .3), t0, .3 if s != "end" else .38)
    else:
        if q == 0: put(mus, pad([m - 12 for m in tri[:3]], 4 * B + .3), t0, .16)
    if s in ("A", "drop", "fin"):
        put(drm, K, t0, .95); duck.append(t0)
        if s == "A" and q in (1, 3) and b >= 12 or s != "A" and q in (1, 3): put(drm, C, t0, .55)
        put(drm, HO, t0 + B / 2, .2 if s != "A" else .13)
        for k in (1, 3): put(drm, H, t0 + k * B / 4, .08)
        if s != "A":
            for k in (1, 3): put(drm, H, t0 + B / 2 + k * B / 4, .06)
        for off in (.5, 1.5, 2.5, 3.5) if False else (0.5,):
            pass
        # бас на офф-битах
        put(mus, bass(r + (12 if q % 2 else 0), B * .45), t0 + B / 2, .6 if s != "A" else .45)
        put(mus, bass(r, B * .42), t0 + B * .02, .0)
    if s in ("drop", "fin"):
        for off in (0.0, .75, 1.5, 2.5) if q == 0 else ():
            put(mus, stab(tri), t0 + off * B, .30)
        for j in range(2):
            m = arp[bar % 4][(q * 2 + j) % 8]; put(mus, pluck(m), t0 + j * B / 2, .26)
    if s == "A" and b >= 12 and q == 0:
        for off in (0.0, 1.5): put(mus, stab(tri, .25), t0 + off * B, .16)
    if s == "A" and b >= 16:
        for j in range(2): put(mus, pluck(arp[bar % 4][(q * 2 + j) % 8]), t0 + j * B / 2, .15)
    if s == "end" and q == 0:
        for j, m in enumerate(tri): put(mus, pluck(m + 12, .9), t0 + j * .03, .18)
# акценты структуры
sfx = np.zeros(N, np.float32)
for rb, L in ((0, 4), (20, 4), (40, 4)): put(sfx, riser(L * B), (rb if rb else 0) * B, .45)
for hb in (4, 24, 44, 54): put(sfx, boom(), hb * B, .8)
for i, cb in enumerate(cuts): put(sfx, tom(150 + 40 * (i % 3)), cb * B - .01, .55)
gain = np.ones(N, np.float32)
for t0 in duck:
    i = int(t0 * SR); m = min(int(.22 * SR), N - i)
    if m > 0: gain[i:i + m] = np.minimum(gain[i:i + m], 1 - .6 * np.exp(-tt(m) / .09))
mix = (mus * gain + drm) * 1.0
mix = np.tanh(mix * 1.1 + sfx * .8); mix /= max(np.abs(mix).max(), 1e-6); mix *= .85
e = int((TOT * B) * SR); fo = int(1.3 * SR); mix[e - fo:e] *= np.linspace(1, 0, fo) ** 1.4; mix[e:] = 0
with wave.open(sys.argv[2], "wb") as o:
    o.setnchannels(1); o.setsampwidth(2); o.setframerate(SR); o.writeframes((mix[:e + int(.0)] * 32767).astype(np.int16).tobytes())
