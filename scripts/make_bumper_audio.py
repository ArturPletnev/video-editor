#!/usr/bin/env python3
"""Звук заставок Show Bar: make_bumper_audio.py intro|outro <выход.wav>. intro 2.4 с: нарастающий тональный свайп и два звона бокалов; outro 3.2 с: тёплый аккорд электропиано и звон. Без шума."""
import sys, wave
import numpy as np
SR = 48000; mode, out = sys.argv[1], sys.argv[2]; DUR = 2.4 if mode == "intro" else 3.2
tt = lambda n: np.arange(n) / SR; f = lambda m: 440 * 2 ** ((m - 69) / 12); N = int(DUR * SR); buf = np.zeros(N, np.float32)
def put(x, t, g=1.0):
    i = int(round(t * SR)); n = min(len(x), N - i)
    if n > 0: buf[i:i + n] += x[:n] * g
env = lambda n, a=.002, dec=.3: np.minimum(tt(n) / a, 1) * np.exp(-tt(n) / dec)
def clink(fr=3136): n = int(1.1 * SR); t = tt(n); return ((np.sin(2 * np.pi * fr * t) + .7 * np.sin(2 * np.pi * fr * 1.335 * t) + .5 * np.sin(2 * np.pi * fr * 1.78 * t)) * env(n, .001, .22) * .5).astype(np.float32)
def rhodes(m, L=1.8): n = int(L * SR); t = tt(n); fr = f(m); return (np.sin(2 * np.pi * fr * t + 1.4 * np.exp(-t * 5) * np.sin(2 * np.pi * fr * t)) * env(n, .003, .7)).astype(np.float32)
def riser(L): n = int(L * SR); t = tt(n); fr = 300 * 2 ** (t / L * 2.6); ph = np.cumsum(fr) / SR; return (np.sin(2 * np.pi * ph) * (t / L) ** 2 * .4).astype(np.float32)
if mode == "intro": put(riser(.7), .05, .6); put(clink(3136), .75, .8); put(clink(4186), .95, .5); put(rhodes(60, 1.6), .75, .25); put(rhodes(67, 1.6), .75, .2)
else: put(clink(3136), .15, .6); [put(rhodes(m, 2.8), .1, .22) for m in (60, 63, 67, 72)]
fo = int(.5 * SR); buf[-fo:] *= np.linspace(1, 0, fo); buf = np.tanh(buf * 1.1)
with wave.open(out, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(np.stack([buf, buf], 1), -1, 1) * 32767).astype(np.int16).tobytes())
print(out)
