#!/usr/bin/env python3
"""Ролик «тигр и Bugatti»: склейка без обрыва (вырез рассинхрона в обеих половинах), голос с диктофона, улица и птицы (синтез, без шипения).
Запуск: python scripts/build_tiger_story.py <compare.mp4> <запись2.m4a> <запись4.m4a> <папка> <выход.mp4>"""
import sys, subprocess, pathlib, wave
import numpy as np
CMP, V2, V4, PRJ, OUT = sys.argv[1], sys.argv[2], sys.argv[3], pathlib.Path(sys.argv[4]), sys.argv[5]
PRJ.mkdir(parents=True, exist_ok=True)
A, B, X = 21.6, 24.0, 0.3            # вырезаем A..B, кроссфейд X
DUR_IN = 31.0; TOTAL = A + (DUR_IN - B) - X
SR = 48000; N = int(TOTAL * SR); rng = np.random.default_rng(7)
def load(path, ss=0.0):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(ss), "-i", path, "-vn", "-ac", "1", "-ar", str(SR), "-af", "highpass=f=80", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()
def put(buf, x, t, g=1.0):
    i = int(round(t * SR)); n = max(0, min(len(x), len(buf) - i))
    if i >= 0 and n > 0: buf[i:i + n] += x[:n] * g
# голос: «Пойдем, тигр!» в начале, затем запись 2 со сдвигом +1,0 с («так-то лучше» попадает на смену погоды на 19 с)
voice = np.zeros(N, dtype=np.float32)
v4 = load(V4, 1.5); v4 = v4 / max(np.abs(v4).max(), 1e-6) * .8; put(voice, v4, 0.1)
v2 = load(V2); v2 = v2 / max(np.abs(v2).max(), 1e-6) * .8; put(voice, v2, 1.0)
# улица: тихий низкий гул + далёкие машины (плавные проезды)
def lp(x, a): 
    y = np.empty_like(x); s = 0.0
    for i, v in enumerate(x): s += a * (v - s); y[i] = s
    return y
t = np.arange(N) / SR
hum = lp(rng.standard_normal(N).astype(np.float32), 0.004); hum = hum / np.abs(hum).max() * .5
street = hum * (0.6 + 0.4 * np.sin(2 * np.pi * t / 9))
for tc in (4.5, 12.0, 17.0, 25.0):
    env = np.exp(-((t - tc) / 1.4) ** 2).astype(np.float32); street += env * lp(rng.standard_normal(N).astype(np.float32), 0.01) * 3
street = street / np.abs(street).max() * .6
# птицы: щебет синусоидой с вибрато, мало до 19 с, много после смены погоды
def chirp(f0, f1, L):
    n = int(L * SR); tt = np.arange(n) / SR; f = f0 + (f1 - f0) * (tt / L) ** 1.3 + 120 * np.sin(2 * np.pi * 38 * tt)
    return (np.sin(np.cumsum(f) / SR * 2 * np.pi) * np.sin(np.pi * tt / L) ** 2).astype(np.float32)
birds = np.zeros(N, dtype=np.float32)
def song(t0, base, g):
    for k in range(rng.integers(3, 7)): put(birds, chirp(base * rng.uniform(.9, 1.1), base * rng.uniform(1.1, 1.5), rng.uniform(.06, .13)), t0 + k * rng.uniform(.11, .17), g)
for tc in np.arange(19.2, TOTAL - .5, 1.35): song(tc + rng.uniform(0, .5), rng.choice([3200, 3800, 4500, 5200]), .55 * rng.uniform(.6, 1))
for tc in (6.0, 13.5): song(tc, 3500, .18)
birds = birds / np.abs(birds).max()
fade = np.clip((t - 18.8) / 1.0, 0, 1)
mix = voice * 1.0 + street * .22 + birds * (.07 + .16 * fade)
mix = mix / max(np.abs(mix).max(), 1e-6) * .9
with wave.open(str(PRJ / "mix.wav"), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())
fc = (f"[0:v]trim=0:{A},setpts=PTS-STARTPTS,settb=AVTB[a];[0:v]trim={B}:{DUR_IN},setpts=PTS-STARTPTS,settb=AVTB[b];"
      f"[a][b]xfade=transition=fade:duration={X}:offset={A - X},format=yuv420p[v]")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", CMP, "-i", str(PRJ / "mix.wav"), "-filter_complex", fc, "-map", "[v]", "-map", "1:a",
    "-af", f"afade=t=in:d=0.1,afade=t=out:st={TOTAL - .8:.2f}:d=0.8,loudnorm=I=-14:TP=-1.5:LRA=11", "-t", f"{TOTAL:.2f}", "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", OUT], check=True)
print("ГОТОВО", round(TOTAL, 2))
