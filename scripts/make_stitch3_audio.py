#!/usr/bin/env python3
"""Музыка и звуки для ролика «Стич выглядывает»: make_stitch2_audio.py <папка> [длина_с]
Современный мультяшный саунд: 100 BPM, поп-ритм (мягкий бас, щелчки, клэп), пиццикато и маримба, мультяшные писки и «поп». Только синтез, без шума."""
import sys, wave, pathlib
import numpy as np
SR = 48000; out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); DUR = float(sys.argv[2]) if len(sys.argv) > 2 else 27.0
N = int((DUR + .5) * SR); tt = lambda n: np.arange(n) / SR; fm = lambda m: 440 * 2 ** ((m - 69) / 12)
def put(b, x, t, g=1.0):
    i = int(round(t * SR))
    if i >= len(b) or i < 0: return
    n = min(len(x), len(b) - i); b[i:i + n] += x[:n] * g
def glide(f0, f1, L, vib=0., vr=0., a=.004, d=None, harm=.25):
    n = int(L * SR); t = tt(n); fr = f0 * (f1 / f0) ** (t / L) * (1 + vib * np.sin(2 * np.pi * vr * t)); ph = np.cumsum(fr) / SR * 2 * np.pi
    e = np.minimum(t / a, 1) * (np.exp(-t / d) if d else np.minimum((L - t) / .02, 1).clip(0, 1))
    return ((np.sin(ph) + harm * np.sin(2 * ph)) * e).astype(np.float32)
def pop(): return glide(260, 1100, .09, d=.05)
def unpop(): return glide(1100, 260, .09, d=.05)
def squeak(f0=900, f1=1500, L=.22): return glide(f0, f1, L, vib=.03, vr=22, d=L * .6)
def gasp(): return glide(500, 1700, .14, vib=.02, vr=18, a=.01, d=.08)
def boing(up=True): return glide(220, 640, .3, vib=.05, vr=14, d=.18) if up else glide(640, 180, .3, vib=.05, vr=14, d=.18)
def whoosh(f0, f1, L): return glide(f0, f1, L, a=L * .4, d=None, harm=.1) * .8
def giggle(b, t0, g=1.): [put(b, squeak(900 + 80 * k, 1300 + 120 * k, .09), t0 + k * .1, .8 * g) for k in range(4)]
def pluck(m, L=.4, g=1.): n = int(L * SR); t = tt(n); f = fm(m); x = (np.sin(2 * np.pi * f * t) + .3 * np.sin(4 * np.pi * f * t) * np.exp(-t * 20)) * np.exp(-t * 11); return (x * np.minimum(t / .002, 1) * g).astype(np.float32)
def marimba(m, L=.5): n = int(L * SR); t = tt(n); f = fm(m); x = (np.sin(2 * np.pi * f * t) + .5 * np.sin(2 * np.pi * f * 3.9 * t) * np.exp(-t * 30)) * np.exp(-t * 7); return (x * np.minimum(t / .002, 1)).astype(np.float32)
def bass(m, L=.35): n = int(L * SR); t = tt(n); f = fm(m); x = (np.sin(2 * np.pi * f * t) + .25 * np.sin(4 * np.pi * f * t)) * np.exp(-t * 6); return (x * np.minimum(t / .006, 1)).astype(np.float32)
def kick(): n = int(.25 * SR); t = tt(n); return (np.sin(np.cumsum(50 + 110 * np.exp(-t * 35)) / SR * 2 * np.pi) * np.exp(-t * 11)).astype(np.float32)
def clap(): n = int(.12 * SR); t = tt(n); x = sum(np.sin(2 * np.pi * f * t) for f in (1500, 2300, 3100)) * np.exp(-t * 55) / 3; return x.astype(np.float32)
def tick(): n = int(.04 * SR); t = tt(n); return (np.sin(2 * np.pi * 6000 * t) * np.exp(-t * 160) * .4).astype(np.float32)
# музыка: 100 BPM, Am-F-C-G, мажорно-поп
B = 60 / 100; music = np.zeros(N, dtype=np.float32)
chords = [(45, (57, 60, 64)), (41, (57, 60, 65)), (48, (55, 60, 64)), (43, (55, 59, 62))]
for bar in range(int(DUR / (4 * B)) + 2):
    r, ch = chords[bar % 4]; t0 = bar * 4 * B
    if t0 < 2.8 and bar == 0: pass
    for k in (0, 1.5, 2, 3.5): put(music, bass(r), t0 + k * B, .55)
    for k in (0, 2.5): put(music, kick(), t0 + k * B, .55)
    for k in (1, 3): put(music, clap(), t0 + k * B, .35)
    for k in range(8): put(music, tick(), t0 + (k + .5) * B / 2, .5)
    for k in (.5, 1.5, 2.5, 3.5):  # пиццикато-стаккато аккорд
        for m in ch: put(music, pluck(m + 12, .3), t0 + k * B, .13)
    mel = [(0, 76), (.5, 79), (1, 81), (1.5, 79), (2, 76), (3, 74)] if bar % 2 == 0 else [(0, 77), (.5, 81), (1, 84), (1.5, 81), (2, 79), (3, 76)]
    for k, m in mel: put(music, marimba(m), t0 + k * B, .35)
# звуки по событиям ролика (время ролика = время исходника − 9 с):
# 1-е выглядывание 3.5–5.5, прячется на повороте 5.5–7.3; 2-е выглядывание 8.3–10.3, прячется 10.3–10.9
sfx = np.zeros(N, dtype=np.float32)
put(sfx, pop(), 3.9, .8); put(sfx, squeak(800, 1500, .2), 4.0, .5)
put(sfx, gasp(), 5.5, .8); put(sfx, whoosh(400, 1800, .4), 5.5, .3); put(sfx, unpop(), 6.9, .8); put(sfx, squeak(1700, 900, .2), 6.0, .5)
put(sfx, pop(), 8.7, .8); put(sfx, squeak(850, 1600, .2), 8.8, .5)
put(sfx, gasp(), 10.3, .8); put(sfx, whoosh(400, 1800, .3), 10.3, .3); put(sfx, unpop(), 10.7, .8); put(sfx, squeak(1700, 900, .15), 10.4, .5)
for name, x in (("music", music), ("sfx", sfx)):
    x = x[:int(DUR * SR)]; x = x / max(1e-9, np.abs(x).max()) * .9
    with wave.open(str(out / f"{name}.wav"), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype(np.int16).tobytes())
print("ok")
