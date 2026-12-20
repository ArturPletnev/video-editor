#!/usr/bin/env python3
"""Мягкий грув для ролика с коктейлями (108 BPM, Cm-Ab-Eb-Bb, свинг-хэты, роудс-аккорды, маримба, бас-синус, звон бокалов в кульминации).
usage: make_music_cocktail.py <beats_total> <out.wav> <json-список битов склеек>. Структура: интро 0-4, грув 4-20, кульминация 20-33, хвост 33+."""
import json, sys, wave
import numpy as np
SR = 48000; BPM = 108; B = 60 / BPM
TOT = int(sys.argv[1]); cuts = json.loads(sys.argv[3]); N = int((TOT * B + .5) * SR)
rng = np.random.default_rng(77); tt = lambda n: np.arange(n) / SR; f = lambda m: 440 * 2 ** ((m - 69) / 12)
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
def kick():
    n = int(.3 * SR); t = tt(n); ph = np.cumsum(46 + 90 * np.exp(-t * 32)) / SR
    return (np.sin(2 * np.pi * ph) * np.exp(-t * 9)).astype(np.float32)
def snap():
    n = int(.2 * SR); t = tt(n); x = hp(rng.standard_normal(n), 2200) * np.exp(-t * 26) * .5 + np.sin(2 * np.pi * 190 * t) * np.exp(-t * 30) * .5
    return x.astype(np.float32)
def hat(a=1.):
    n = int(.05 * SR); return (hp(rng.standard_normal(n), 8000) * np.exp(-tt(n) * 100) * a).astype(np.float32)
def rhodes(m, L=1.2):
    n = int(L * SR); t = tt(n); fr = f(m)
    x = np.sin(2 * np.pi * fr * t + 1.4 * np.exp(-t * 9) * np.sin(2 * np.pi * fr * 14 * t)) * np.exp(-t * 2.2) + .3 * np.sin(2 * np.pi * fr * 2 * t) * np.exp(-t * 5)
    return (x * np.minimum(t / .003, 1) * np.clip((L - t) / .05, 0, 1)).astype(np.float32)
def marimba(m, L=.45):
    n = int(L * SR); t = tt(n); fr = f(m)
    return ((np.sin(2 * np.pi * fr * t) + .35 * np.sin(2 * np.pi * fr * 4 * t) * np.exp(-t * 30)) * np.exp(-t * 8) * np.minimum(t / .001, 1)).astype(np.float32)
def sub(m, L):
    n = int(L * SR); t = tt(n); x = np.sin(2 * np.pi * f(m) * t) + .25 * np.sin(4 * np.pi * f(m) * t)
    return (x * np.minimum(t / .008, 1) * np.clip((L - t) / .04, 0, 1)).astype(np.float32)
def pad(ms, L):
    n = int(L * SR); t = tt(n); x = sum(np.sin(2 * np.pi * f(m) * t) + .5 * np.sin(2 * np.pi * f(m) * 1.004 * t + 1) for m in ms) / len(ms)
    return (x * np.minimum(t / .5, 1) * np.clip((L - t) / .4, 0, 1)).astype(np.float32)
def tom(fr):
    n = int(.3 * SR); t = tt(n); ph = np.cumsum(fr * (1 + .6 * np.exp(-t * 18))) / SR
    return (np.sin(2 * np.pi * ph) * np.exp(-t * 15)).astype(np.float32)
def glass(m, L=1.6):
    n = int(L * SR); t = tt(n); fr = f(m)
    x = sum(a * np.sin(2 * np.pi * fr * r * t) * np.exp(-t * d) for r, a, d in ((1, 1, 2.2), (2.76, .5, 3.5), (5.4, .25, 5)))
    return (x * np.minimum(t / .001, 1)).astype(np.float32)
def riser(L):
    n = int(L * SR); t = tt(n); ph = np.cumsum(200 * 2 ** (t / L * 3)) / SR
    return (np.sin(2 * np.pi * ph) * (t / L) ** 2 * .45).astype(np.float32)
def boom():
    n = int(1.2 * SR); t = tt(n); ph = np.cumsum(48 + 60 * np.exp(-t * 10)) / SR
    return (np.sin(2 * np.pi * ph) * np.exp(-t * 2.6)).astype(np.float32)
K, SN = kick(), snap()
ch = [(36, [60, 63, 67, 70]), (32, [60, 63, 68, 72]), (39, [58, 63, 67, 70]), (34, [58, 62, 65, 70])]
mel = [[79, 75, 72, 75, 79, 82, 79, 75], [80, 75, 72, 75, 80, 84, 80, 75], [79, 75, 70, 75, 79, 82, 79, 75], [77, 74, 70, 74, 77, 82, 77, 74]]
mus = np.zeros(N, np.float32); drm = np.zeros(N, np.float32); duck = []
sw = .16 * B
for b in range(TOT):
    t0 = b * B; q = b % 4; bar = b // 4; r, tri = ch[bar % 4]
    s = "intro" if b < 4 else "A" if b < 20 else "peak" if b < 33 else "end"
    if q == 0:
        if s == "intro": put(mus, pad([m - 12 for m in tri[:3]], 4 * B + .3), t0, .3)
        elif s == "end": put(mus, pad([m - 12 for m in tri[:3]], 4 * B + .3), t0, .35)
        else:
            put(mus, pad([m - 12 for m in tri[:3]], 4 * B + .3), t0, .14)
            for j, m in enumerate(tri): put(mus, rhodes(m, 2 * B), t0 + j * .012, .16)
            put(mus, rhodes(tri[0] + 0, 1.2 * B), t0 + 2.5 * B, .12)
    if s in ("A", "peak"):
        if s == "peak" or b >= 8 or q in (0, 2): put(drm, K, t0, .95); duck.append(t0)
        if s == "peak" and q in (1, 3) or s == "A" and b >= 12 and q in (1, 3): put(drm, SN, t0, .5)
        for k in range(2):
            put(drm, hat(.12 if k == 0 else .18), t0 + k * B / 2 + (sw if k else 0), 1)
        put(drm, hat(.1), t0 + B / 4, 1); put(drm, hat(.1), t0 + 3 * B / 4 + sw, 1)
        put(mus, sub(r, B * .8), t0 + (0 if q % 2 == 0 else .5 * B), .55)
        if q == 3: put(mus, sub(r + 7, B * .4), t0 + 1.5 * B * .5 + B * .5, .4)
    if s == "A" and b >= 8:
        for j in range(2): put(mus, marimba(mel[bar % 4][(q * 2 + j) % 8] - 12), t0 + j * B / 2 + (sw if j else 0), .16)
    if s == "peak":
        for j in range(2): put(mus, marimba(mel[bar % 4][(q * 2 + j) % 8]), t0 + j * B / 2 + (sw if j else 0), .3)
        if q == 0: put(mus, glass(mel[bar % 4][0] + 12), t0 + B * 3.5, .18)
        if q == 2: put(mus, glass(mel[bar % 4][4] + 12), t0 + B * .5, .14)
    if s == "end" and q == 0:
        for j, m in enumerate(tri): put(mus, glass(m + 12, 2.2), t0 + j * .05, .16)
sfx = np.zeros(N, np.float32)
for rb in (0, 16): put(sfx, riser(4 * B), rb * B, .4)
for hb in (4, 20, 33): put(sfx, boom(), hb * B, .75)
for i, cb in enumerate(cuts): put(sfx, tom(170 + 35 * (i % 3)), cb * B - .01, .5)
for k in range(8): put(sfx, glass(91 - k % 3 * 3, .9), 20 * B + k * .035, .05)
gain = np.ones(N, np.float32)
for t0 in duck:
    i = int(t0 * SR); m = min(int(.2 * SR), N - i)
    if m > 0: gain[i:i + m] = np.minimum(gain[i:i + m], 1 - .5 * np.exp(-tt(m) / .08))
mix = np.tanh((mus * gain + drm) * 1.1 + sfx * .8); mix /= max(np.abs(mix).max(), 1e-6); mix *= .85
e = int(TOT * B * SR); fo = int(1.3 * SR); mix[e - fo:e] *= np.linspace(1, 0, fo) ** 1.4
with wave.open(sys.argv[2], "wb") as o:
    o.setnchannels(1); o.setsampwidth(2); o.setframerate(SR); o.writeframes((mix[:e] * 32767).astype(np.int16).tobytes())
