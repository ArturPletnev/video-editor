#!/usr/bin/env python3
"""Ролик «тигр и Bugatti»: склейка без обрыва (вырез рассинхрона в обеих половинах), голос с диктофона, улица и птицы (синтез, без шипения).
Запуск: python scripts/build_tiger_story.py <compare.mp4> <голос.m4a> <улица.mp3> <папка> <выход.mp4>
Голос записан под исходный 31-секундный ролик (отсчёт с 0): до выреза идёт как есть, после выреза сдвигается на тот же сдвиг, что и видео."""
import sys, subprocess, pathlib, wave
import numpy as np
CMP, V5, ST, PRJ, OUT = sys.argv[1], sys.argv[2], sys.argv[3], pathlib.Path(sys.argv[4]), sys.argv[5]
PRJ.mkdir(parents=True, exist_ok=True)
A, B, X = 22.0, 23.2, 0.3            # вырезаем A..B (в паузе речи), кроссфейд X
DUR_IN = 31.0; SHIFT = B - A + X; HOLD = 1.3; TOTAL = A + (DUR_IN - B) - X + HOLD
SR = 48000; N = int(TOTAL * SR); rng = np.random.default_rng(7)
def load(path, ss=0.0):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(ss), "-i", path, "-vn", "-ac", "1", "-ar", str(SR), "-af", "highpass=f=80", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()
def put(buf, x, t, g=1.0):
    i = int(round(t * SR)); n = max(0, min(len(x), len(buf) - i))
    if i >= 0 and n > 0: buf[i:i + n] += x[:n] * g
# голос: запись нарезана по паузам и расставлена по событиям видео (время в записи -> время в ролике)
# «здесь тепло» на смене погоды (19,0 с); «ээээ» перед посадкой сокращено; «Всем привет» подтянуто по громкости и не обрезается
voice = np.zeros(N, dtype=np.float32)
v = load(V5)
def chunk(a, b, o, g=None, fade=0.015):
    x = v[int(a * SR):int(b * SR)].copy(); n = int(fade * SR)
    x[:n] *= np.linspace(0, 1, n); x[-n:] *= np.linspace(1, 0, n)
    x = x / max(np.abs(x).max(), 1e-6) * (g if g else .8); put(voice, x, o)
chunk(4.9, 9.5, 4.9)                        # «И тигр, давай пошли со мной»
chunk(10.0, 11.3, 10.0); chunk(12.1, 13.85, 11.3)   # «давай, давай, пойдем» без 0,8 с тишины
chunk(14.3, 19.2, 13.0)                     # «Так, район у нас тихий, спокойный, элитный»
chunk(19.55, 22.7, 17.95)                   # «Кстати, здесь тепло» на смене погоды, «вот, пожалуйста»
# «ээээ»: оставляем 0,27 с, вырезаем 23,72–24,30 с, стык кроссфейдом 30 мс
c5a = v[int(23.20 * SR):int(23.72 * SR)]; c5b = v[int(24.30 * SR):int(28.8 * SR)]
n = int(.03 * SR); c5 = np.concatenate([c5a[:-n], c5a[-n:] * np.linspace(1, 0, n) + c5b[:n] * np.linspace(0, 1, n), c5b[n:]])
k = int(.015 * SR); c5[:k] *= np.linspace(0, 1, k); c5[-k:] *= np.linspace(1, 0, k)
c5 = c5 / max(np.abs(c5).max(), 1e-6) * .8; put(voice, c5, 23.06)   # «пошли» -> 24,6 с, перед дверью машины
chunk(30.8, 31.7, 29.0, g=.8)               # «Всем привет!» в конце, до затухания
# улица: запись Артура (zvuk-ulicy.mp3), со 2-й секунды, зациклена не нужна (57 с)
street = load(ST, 0.0)
if len(street) < N: street = np.concatenate([street, street[::-1]])  # если короче ролика, продлеваем зеркально, без стыка
street = street[:N]; street = street / max(np.sqrt((street ** 2).mean()), 1e-6) * .017   # по среднему уровню, спокойный фон (в файле уже есть птицы)
t = np.arange(N) / SR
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
mix = voice * 1.0 + street * np.minimum(1, np.minimum(t / 1.0, (TOTAL - t) / 1.0))
mix = mix / max(np.abs(mix).max(), 1e-6) * .9
with wave.open(str(PRJ / "mix.wav"), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())
# громкость: постоянное усиление до -14 LUFS (динамический loudnorm подтягивает тихие паузы, и улица звучит громко)
m = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(PRJ / "mix.wav"), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
LUFS = float([l for l in m.splitlines() if l.strip().startswith("I:")][-1].split()[1]); GAIN = -14.0 - LUFS
fc = (f"[0:v]trim=0:{A},setpts=PTS-STARTPTS,settb=AVTB[a];[0:v]trim={B}:{DUR_IN},setpts=PTS-STARTPTS,settb=AVTB[b];"
      f"[a][b]xfade=transition=fade:duration={X}:offset={A - X},tpad=stop_mode=clone:stop_duration={HOLD},fade=t=out:st={TOTAL - .5:.2f}:d=0.5,format=yuv420p[v]")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", CMP, "-i", str(PRJ / "mix.wav"), "-filter_complex", fc, "-map", "[v]", "-map", "1:a",
    "-af", f"afade=t=in:d=0.1,afade=t=out:st={TOTAL - .8:.2f}:d=0.8,volume={GAIN:.2f}dB,alimiter=limit=0.85:level=false", "-t", f"{TOTAL:.2f}", "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", OUT], check=True)
print("ГОТОВО", round(TOTAL, 2))
