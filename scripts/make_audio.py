#!/usr/bin/env python3
"""Музыка + SFX + голос -> projects/<p>/mix.wav. usage: make_audio.py <проект> [--bpm 116] [--music файл.wav]
Музыка синтезируется (свободна от авторских прав); можно подставить свой трек через --music (он заменит синтез).
Музыка автоматически приглушается, пока звучит голос (ducking)."""
import argparse, json, pathlib, subprocess, wave
import numpy as np
SR = 48000
root = pathlib.Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser(); ap.add_argument("proj"); ap.add_argument("--bpm", type=float, default=116); ap.add_argument("--music")
a = ap.parse_args()
d = root / "projects" / a.proj
props = json.load(open(d / "props.json")); dur = props["durationSec"]
N = int((dur + 0.3) * SR); rng = np.random.default_rng(7)

def read_wav(p):
    with wave.open(str(p)) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
        return x.reshape(-1, w.getnchannels()).mean(1)
def put(buf, x, t, g=1.0):
    i = int(t * SR)
    if i >= len(buf): return
    if i < 0: x = x[-i:]; i = 0
    n = min(len(x), len(buf) - i); buf[i:i + n] += x[:n] * g
def tt(n): return np.arange(n) / SR
def env(n, atk=0.003, dec=0.2): t = tt(n); return np.minimum(t / atk, 1) * np.exp(-t / dec)
def lp(x, cut):                       # однополюсный ФНЧ, cut — массив или число (Гц)
    c = np.broadcast_to(cut, x.shape); y = np.empty_like(x); s = 0.0
    for i in range(len(x)):
        al = 1 - np.exp(-2 * np.pi * c[i] / SR); s += al * (x[i] - s); y[i] = s
    return y
def hp(x, cut): return x - lp(x, cut)
f = lambda n: 440 * 2 ** ((n - 69) / 12)

# ---------- инструменты ----------
def kick():
    n = int(.28 * SR); t = tt(n); fr = 48 + 110 * np.exp(-t * 28); return np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t * 11)
def clap():
    n = int(.22 * SR); x = hp(rng.standard_normal(n).astype(np.float32), 900); e = np.exp(-tt(n) * 22)
    for k in (0.012, 0.024): e += 0.6 * np.exp(-np.clip(tt(n) - k, 0, None) * 22) * (tt(n) > k)
    return x * e * 0.5
def hat(open_=False):
    n = int((.16 if open_ else .05) * SR); return hp(rng.standard_normal(n).astype(np.float32), 6000) * np.exp(-tt(n) * (14 if open_ else 70))
def bass(m, L):
    n = int(L * SR); t = tt(n); x = np.sin(2 * np.pi * f(m) * t) + 0.35 * np.sin(4 * np.pi * f(m) * t)
    return x * np.minimum(t / .005, 1) * np.exp(-t * 4.5)
def pluck(m, L=.28):
    n = int(L * SR); t = tt(n); x = sum(np.sin(2 * np.pi * f(m) * k * t) / k ** 1.4 for k in (1, 2, 3, 4)); return x * env(n, .002, .09)
def pad(ms, L):
    n = int(L * SR); t = tt(n); x = sum(np.sin(2 * np.pi * f(m) * t) + 0.5 * np.sin(2 * np.pi * f(m) * 1.004 * t) for m in ms)
    return x * np.minimum(t / .25, 1) * np.minimum((L - t) / .25, 1) / len(ms)

def synth_music():
    out = np.zeros(N, np.float32); beat = 60 / a.bpm; bar = beat * 4
    chords = [(57, [57, 60, 64]), (53, [53, 57, 60]), (48, [48, 52, 55]), (55, [55, 59, 62])]   # Am F C G
    K, C, H, HO = kick(), clap(), hat(), hat(True)
    for b in range(int(dur / bar) + 2):
        root_, tri = chords[b % 4]; t0 = b * bar
        put(out, pad([m + 12 for m in tri], bar), t0, 0.10)
        for s in range(16):                                   # арпеджио по 16-м
            m = tri[[0, 1, 2, 1][s % 4]] + 12 + (12 if s % 8 == 7 else 0)
            put(out, pluck(m), t0 + s * beat / 4, 0.16 if s % 2 == 0 else 0.10)
        for k in range(4):
            if b > 0 or k >= 1: put(out, K, t0 + k * beat, 0.9)
            if b > 0 and k in (1, 3): put(out, C, t0 + k * beat, 0.45)
            put(out, bass(root_ - 12, beat * 0.45), t0 + k * beat + beat / 2, 0.42)
        for s in range(8): put(out, HO if s == 7 else H, t0 + s * beat / 2 + (beat / 4 if s % 2 else 0) * 0, 0.14 if s % 2 else 0.09)
    out = np.tanh(out * 1.3); out /= max(np.abs(out).max(), 1e-6)
    fade = int(1.3 * SR); out[-fade:] *= np.linspace(1, 0, fade) ** 1.5
    fi = int(.4 * SR); out[:fi] *= np.linspace(0, 1, fi)
    return out

# ---------- SFX ----------
def whoosh(L=.42):
    """Переход без шипения: тональный «свайп» (синус с глиссандо вверх) + мягкий низкий удар в конце.
    Шум не используем: белый шум в верхах даёт шипение."""
    n = int(L * SR); t = tt(n)
    fr = 180 * (2 ** (t / L * 3.2))                              # ~180 -> 1650 Гц
    sw = np.sin(2 * np.pi * np.cumsum(fr) / SR) + 0.3 * np.sin(4 * np.pi * np.cumsum(fr) / SR)
    sw = sw * np.sin(np.pi * t / L) ** 2 * 0.45
    hit = np.sin(2 * np.pi * np.cumsum(70 + 60 * np.exp(-t * 25)) / SR) * np.exp(-np.clip(t - L * 0.82, 0, None) * 18) * (t > L * 0.82) * 1.2
    return (sw + hit).astype(np.float32)
def pop():
    n = int(.14 * SR); t = tt(n); return np.sin(2 * np.pi * np.cumsum(260 + 700 * np.exp(-t * 40)) / SR) * np.exp(-t * 28)
def ding():
    n = int(.9 * SR); t = tt(n); return (np.sin(2 * np.pi * 1318 * t) + 0.5 * np.sin(2 * np.pi * 1975 * t) + 0.25 * np.sin(2 * np.pi * 2637 * t)) * env(n, .002, .22) * 0.5
def tada():
    out = np.zeros(int(1.6 * SR), np.float32)
    for i, m in enumerate((72, 76, 79, 84)): put(out, np.sin(2 * np.pi * f(m) * tt(int(1 * SR))) * env(int(1 * SR), .003, .3) + 0.3 * np.sin(4 * np.pi * f(m) * tt(int(1 * SR))) * env(int(1 * SR), .003, .2), i * .07, .55)
    return out
def crash():
    n = int(1.3 * SR); return hp(rng.standard_normal(n).astype(np.float32), 4500) * np.exp(-tt(n) * 3.2) * 0.5

music = synth_music() if not a.music else None
if a.music:
    mm = read_wav(a.music); music = np.resize(mm, N).astype(np.float32); music[-int(1.3*SR):] *= np.linspace(1, 0, int(1.3*SR))
voice = read_wav(d / "voice.wav"); vb = np.zeros(N, np.float32); vb[:min(N, len(voice))] = voice[:N]

# ducking по огибающей голоса
w = int(.03 * SR); e = np.convolve(np.abs(vb), np.ones(w) / w, "same")
active = (e > 0.02).astype(np.float32)
g = np.empty_like(active); s = 0.0
atk, rel = 1 - np.exp(-1 / (.04 * SR)), 1 - np.exp(-1 / (.35 * SR))
for i, x in enumerate(active): s += (atk if x > s else rel) * (x - s); g[i] = s
music_gain = 0.55 - 0.40 * g

sfx = np.zeros(N, np.float32); W, P, DG = whoosh(), pop(), ding()
for s_ in props["segments"]:
    if s_.get("sfx") == "whoosh": put(sfx, W, max(s_["start"] - 0.28, 0), 0.55)
for an in props["annotations"]:
    put(sfx, P, an["start"], 0.5)
    if an["kind"] == "badge": put(sfx, DG, an["start"] + .05, 0.55)
if "plate" in props["overlays"]: ps = props["overlays"]["plate"]["start"]; put(sfx, crash(), ps, 0.5); put(sfx, tada(), ps + .05, 0.6)

(d / "stems").mkdir(exist_ok=True)
def save(path, x):
    with wave.open(str(path), "wb") as o:
        o.setnchannels(1); o.setsampwidth(2); o.setframerate(SR); o.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())
save(d / "stems/voice.wav", vb); save(d / "stems/music.wav", music * music_gain); save(d / "stems/sfx.wav", sfx)
mix = vb * 1.0 + music * music_gain + sfx
mix = np.tanh(mix * 0.9)
mix = np.stack([mix, mix], 1)
with wave.open(str(d / "mix.wav"), "wb") as o:
    o.setnchannels(2); o.setsampwidth(2); o.setframerate(SR); o.writeframes((mix * 32767).astype(np.int16).tobytes())
print("mix.wav", round(len(mix) / SR, 2), "с")
