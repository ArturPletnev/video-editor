#!/usr/bin/env python3
"""Тёплый домашний трек без ударных (Am-F-C-G, 84 BPM, электропиано + мягкий пэд + бас, лёгкая мелодия).
usage: make_music_home.py <секунд> <out.wav>   Моно 48 кГц, затухание в конце."""
import sys, wave
import numpy as np
SR = 48000; DUR = float(sys.argv[1]); BPM = 84; BEAT = 60 / BPM
N = int((DUR + .2) * SR); tt = lambda n: np.arange(n) / SR; f = lambda m: 440 * 2 ** ((m - 69) / 12)
def put(b, x, t, g=1.):
    i = int(t * SR)
    if i >= len(b): return
    n = min(len(x), len(b) - i); b[i:i + n] += x[:n] * g
def rhodes(m, L=1.6, v=1.):
    n = int(L * SR); t = tt(n); fr = f(m); I = 1.3 * v * np.exp(-t * 3.5)
    x = np.sin(2 * np.pi * fr * t + I * np.sin(2 * np.pi * fr * t))
    return (x * np.minimum(t / .003, 1) * np.exp(-t * 2.2)).astype(np.float32)
def pad(ms, L):
    n = int(L * SR); t = tt(n)
    x = sum(np.sin(2 * np.pi * f(m) * t) + .5 * np.sin(2 * np.pi * f(m) * 1.004 * t + 1) for m in ms) / len(ms)
    return (x * np.minimum(t / .8, 1) * np.clip((L - t) / .8, 0, 1)).astype(np.float32)
def bass(m, L=1.2):
    n = int(L * SR); t = tt(n); return (np.sin(2 * np.pi * f(m) * t) * np.minimum(t / .01, 1) * np.exp(-t * 2.5)).astype(np.float32)
chords = [(45, [57, 60, 64, 67]), (41, [57, 60, 65, 69]), (48, [55, 60, 64, 67]), (43, [55, 59, 62, 67])]
mel = [[76, 72, 69, 72], [77, 72, 69, 72], [79, 76, 72, 76], [74, 71, 67, 71]]
out = np.zeros(N, np.float32); bars = int(DUR / (4 * BEAT)) + 2
for k in range(bars):
    t0 = k * 4 * BEAT; r, ch = chords[k % 4]
    put(out, pad([m - 12 for m in ch[:3]], 4 * BEAT + .5), t0, .22)
    put(out, bass(r), t0, .55); put(out, bass(r), t0 + 2.5 * BEAT, .35)
    for j, m in enumerate(ch): put(out, rhodes(m), t0 + j * .012, .16)
    if k >= 1:
        for q in range(4):
            put(out, rhodes(mel[k % 4][q], 1.4), t0 + q * BEAT + (0.5 * BEAT if q % 2 else 0), .12)
out = np.tanh(out * 1.3); out /= np.abs(out).max(); out *= .8
fo = int(1.5 * SR); out[int(DUR * SR) - fo:int(DUR * SR)] *= np.linspace(1, 0, fo); out[int(DUR * SR):] = 0
with wave.open(sys.argv[2], "wb") as o:
    o.setnchannels(1); o.setsampwidth(2); o.setframerate(SR); o.writeframes((out[:int(DUR * SR)] * 32767).astype(np.int16).tobytes())
