#!/usr/bin/env python3
"""Звук для роликов «день с мероприятием»: музыка двух стилей без ударных-шума и тональные эффекты переходов.
Музыка: lofi (76 BPM, Dm9-G7-Cmaj9-Am9, электропиано, мягкий бас) и warm (98 BPM, A-F#m-D-E, гитара Карплюса-Стронга, колокольчики).
Эффекты: tick/tock (часы), pop/chime (пузырьки, звон), knock/click (стук). Белого шума нет."""
import wave
import numpy as np
SR = 48000
tt = lambda n: np.arange(n) / SR
f = lambda m: 440 * 2 ** ((m - 69) / 12)

def put(b, x, t, g=1.0):
    i = int(round(t * SR))
    if i >= len(b) or i + len(x) <= 0: return
    if i < 0: x = x[-i:]; i = 0
    n = min(len(x), len(b) - i); b[i:i + n] += x[:n] * g

def rhodes(m, L=1.8, v=1.0):
    n = int(L * SR); t = tt(n); fr = f(m); I = 1.2 * v * np.exp(-t * 3.2)
    x = np.sin(2 * np.pi * fr * t + I * np.sin(2 * np.pi * fr * t))
    return (x * np.minimum(t / .004, 1) * np.exp(-t * 2.0)).astype(np.float32)
def sbass(m, L=.9):
    n = int(L * SR); t = tt(n); fr = f(m)
    return ((np.sin(2 * np.pi * fr * t) + .2 * np.sin(4 * np.pi * fr * t)) * np.minimum(t / .01, 1) * np.exp(-t * 3.2)).astype(np.float32)
def kick(g=1.):
    n = int(.3 * SR); t = tt(n); ph = np.cumsum(46 + 90 * np.exp(-t * 28)) / SR
    return (np.sin(2 * np.pi * ph) * np.exp(-t * 9) * g).astype(np.float32)
def rim(fr=1700, L=.05):
    n = int(L * SR); t = tt(n); ph = np.cumsum(fr * (1 + .5 * np.exp(-t * 80))) / SR
    return (np.sin(2 * np.pi * ph) * np.exp(-t * 70)).astype(np.float32)
def tickhat():
    n = int(.03 * SR); t = tt(n); return ((np.sin(2 * np.pi * 7400 * t) + np.sin(2 * np.pi * 9900 * t)) * np.exp(-t * 160) * .5).astype(np.float32)
def pad(ms, L):
    n = int(L * SR); t = tt(n)
    x = sum(np.sin(2 * np.pi * f(m) * t) + .5 * np.sin(2 * np.pi * f(m) * 1.003 * t + 1) for m in ms) / len(ms)
    return (x * np.minimum(t / .9, 1) * np.clip((L - t) / .9, 0, 1)).astype(np.float32)
def bell(m, L=1.6):
    n = int(L * SR); t = tt(n); fr = f(m)
    return ((np.sin(2 * np.pi * fr * t) + .35 * np.sin(2 * np.pi * fr * 2.76 * t) * np.exp(-t * 6) + .2 * np.sin(2 * np.pi * fr * 5.4 * t) * np.exp(-t * 12)) * np.minimum(t / .003, 1) * np.exp(-t * 2.8)).astype(np.float32)
_ks = {}
def pluck(m, L=1.4, seed=1):
    k = (m, L)
    if k in _ks: return _ks[k]
    r = np.random.default_rng(seed + m); p = int(SR / f(m)); n = int(L * SR)
    buf = r.uniform(-1, 1, p); buf = np.convolve(buf, np.ones(5) / 5, "same")     # мягкое возбуждение
    out = np.empty(n, np.float64)
    for i in range(n):
        out[i] = buf[i % p]; buf[i % p] = .4985 * (buf[i % p] + buf[(i + 1) % p])
    out *= np.minimum(tt(n) / .002, 1) * np.clip((L - tt(n)) / .1, 0, 1)
    _ks[k] = out.astype(np.float32); return _ks[k]

def music(style, dur, seed=1):
    N = int((dur + .5) * SR); out = np.zeros(N, np.float32); r = np.random.default_rng(seed)
    if style == "lofi":
        BPM = 76; B = 60 / BPM
        ch = [(38, [62, 65, 69, 72, 76]), (43, [59, 62, 65, 69]), (36, [60, 64, 67, 71, 74]), (33, [57, 60, 64, 67, 71])]
        pent = [74, 76, 79, 81, 84, 77]
        for bar in range(int(dur / (4 * B)) + 2):
            t0 = bar * 4 * B; root, tri = ch[bar % 4]
            put(out, pad([m - 12 for m in tri[:3]], 4 * B + .4), t0, .2)
            for off, g in ((0, 1), (2.5, .7)):
                for j, m in enumerate(tri): put(out, rhodes(m, 1.8, g), t0 + off * B + j * .014 + (.03 if off else 0), .12 * g)
                put(out, sbass(root), t0 + off * B, .5 * g)
            put(out, kick(), t0, .55); put(out, kick(), t0 + 2.25 * B, .4)
            put(out, rim(), t0 + B, .22); put(out, rim(1500), t0 + 3 * B, .2)
            for q in range(8): put(out, tickhat(), t0 + q * B / 2 + (B * .12 if q % 2 else 0), .09 if q % 2 else .06)
            if bar >= 1:
                for q in range(2):
                    if r.random() < .8: put(out, bell(int(r.choice(pent)), 1.5), t0 + (1.5 + q * 1.75) * B, .10)
    else:
        BPM = 98; B = 60 / BPM
        ch = [(45, [57, 61, 64, 69]), (42, [54, 57, 61, 66]), (38, [50, 54, 57, 62]), (40, [52, 56, 59, 64])]
        pent = [81, 83, 85, 88, 90, 93]
        for bar in range(int(dur / (4 * B)) + 2):
            t0 = bar * 4 * B; root, tri = ch[bar % 4]
            arp = [tri[0], tri[1], tri[2], tri[3], tri[2], tri[1], tri[2], tri[3]]
            for q, m in enumerate(arp): put(out, pluck(m + 12, 1.2), t0 + q * B / 2, .22 + (.06 if q % 4 == 0 else 0))
            put(out, pluck(root, 1.8), t0, .55); put(out, pluck(root, 1.2), t0 + 2.5 * B, .4)
            put(out, kick(), t0, .5); put(out, kick(), t0 + 2 * B, .4)
            put(out, rim(900, .07), t0 + B, .25); put(out, rim(900, .07), t0 + 3 * B, .25); put(out, rim(1300, .04), t0 + 3.5 * B, .12)
            put(out, pad([m - 12 for m in tri[:3]], 4 * B + .4), t0, .12)
            if bar >= 1:
                for q in range(2): put(out, bell(int(r.choice(pent)), 1.6), t0 + (1 + q * 2) * B + (.5 * B if r.random() < .4 else 0), .09)
    out = np.tanh(out * 1.3); out /= max(np.abs(out).max(), 1e-6); out *= .8
    fo = int(2.0 * SR); e = int(dur * SR); out[e - fo:e] *= np.linspace(1, 0, fo) ** 1.4; out[e:] = 0
    return out[:e]

# ---- эффекты ----
def tick():
    n = int(.04 * SR); t = tt(n); return ((np.sin(2 * np.pi * 2600 * t) * np.exp(-t * 400) + .6 * np.sin(2 * np.pi * 700 * t) * np.exp(-t * 150))).astype(np.float32) * .6
def tock():
    n = int(.12 * SR); t = tt(n); return (np.sin(2 * np.pi * 380 * t) * np.exp(-t * 45) + .4 * np.sin(2 * np.pi * 1900 * t) * np.exp(-t * 300)).astype(np.float32) * .8
def pop(base=420):
    n = int(.14 * SR); t = tt(n); ph = np.cumsum(base * (1 + 1.6 * np.minimum(t / .07, 1))) / SR
    return (np.sin(2 * np.pi * ph) * np.exp(-t * 28) * np.minimum(t / .004, 1)).astype(np.float32) * .7
def chime():
    n = int(.9 * SR); t = tt(n)
    return ((np.sin(2 * np.pi * 1568 * t) + .6 * np.sin(2 * np.pi * 2349 * t) + .3 * np.sin(2 * np.pi * 3136 * t)) * np.exp(-t * 5) * np.minimum(t / .002, 1)).astype(np.float32) * .35
def knock():
    n = int(.25 * SR); t = tt(n); ph = np.cumsum(170 - 90 * np.minimum(t / .08, 1)) / SR
    return (np.sin(2 * np.pi * ph) * np.exp(-t * 26) + .5 * np.sin(2 * np.pi * 1800 * t) * np.exp(-t * 500)).astype(np.float32) * .9
def click():
    n = int(.03 * SR); t = tt(n); return (np.sin(2 * np.pi * 3200 * t) * np.exp(-t * 300)).astype(np.float32) * .5

def save(p, x, ch=1):
    with wave.open(str(p), "wb") as o:
        o.setnchannels(ch); o.setsampwidth(2); o.setframerate(SR); o.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())
