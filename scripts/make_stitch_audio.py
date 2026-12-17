#!/usr/bin/env python3
"""Звуки и музыка для ролика «Стич»: make_stitch_audio.py <папка_стемов> [длина_с]
Пишет sfx.wav (озвучка действий, мультяшная), music.wav (весёлая мелодия на маримбе, до мажор, 120 BPM). Только синтез, без шума и авторских прав.
События (секунды ролика) — в EV ниже, подогнаны по кадрам projects/stitch/stitch_v2."""
import sys, wave, pathlib
import numpy as np
SR = 48000; out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); DUR = float(sys.argv[2]) if len(sys.argv) > 2 else 15.93
N = int((DUR + 0.5) * SR); rng = np.random.default_rng(7)
tt = lambda n: np.arange(n) / SR; fm = lambda m: 440 * 2 ** ((m - 69) / 12)
def put(buf, x, t, g=1.0):
    i = int(round(t * SR))
    if i >= len(buf) or i + len(x) <= 0: return
    if i < 0: x = x[-i:]; i = 0
    n = min(len(x), len(buf) - i); buf[i:i + n] += x[:n] * g
def env(n, a=.004, d=.2): return np.minimum(tt(n) / a, 1) * np.exp(-tt(n) / d)
def glide(f0, f1, L, vib=0.0, vr=0.0, a=.005, d=None, harm=0.25):
    """тональный свайп f0→f1 (экспонента), опц. вибрато; без шума"""
    n = int(L * SR); t = tt(n); fr = f0 * (f1 / f0) ** (t / L) * (1 + vib * np.sin(2 * np.pi * vr * t)); ph = np.cumsum(fr) / SR * 2 * np.pi
    x = np.sin(ph) + harm * np.sin(2 * ph); e = np.minimum(t / a, 1) * (np.exp(-t / d) if d else np.minimum((L - t) / .02, 1).clip(0, 1))
    return (x * e).astype(np.float32)
def knock():  # деревянный «тук»
    n = int(.16 * SR); t = tt(n); x = np.sin(2 * np.pi * 210 * t) * np.exp(-t * 38) + .6 * np.sin(2 * np.pi * 520 * t) * np.exp(-t * 60) + .35 * np.sin(2 * np.pi * 1300 * t) * np.exp(-t * 140)
    return (x * 1.0).astype(np.float32)
def pop(): return glide(260, 1100, .09, d=.05) * 1.0
def squeak(f0=900, f1=1500, L=.22): return glide(f0, f1, L, vib=.03, vr=22, d=L * .6)
def boing(up=True): return glide(220, 640, .3, vib=.05, vr=14, d=.18) if up else glide(640, 180, .3, vib=.05, vr=14, d=.18)
def thump(): n = int(.2 * SR); t = tt(n); ph = np.cumsum(55 + 90 * np.exp(-t * 30)) / SR * 2 * np.pi; return (np.sin(ph) * np.exp(-t * 16)).astype(np.float32)
def slap():  # пятюня: хлопок без шума (клик + глухой удар)
    n = int(.18 * SR); t = tt(n); x = np.sin(2 * np.pi * 150 * t) * np.exp(-t * 28) + .8 * np.sin(2 * np.pi * 1900 * t) * np.exp(-t * 160) + .5 * np.sin(2 * np.pi * 3100 * t) * np.exp(-t * 220)
    return x.astype(np.float32)
def roll(L):  # ролики по столу: низкий гул с дрожью + цокот
    n = int(L * SR); t = tt(n); x = .5 * np.sin(2 * np.pi * 95 * t) * (.6 + .4 * np.sin(2 * np.pi * 17 * t)) + .25 * np.sin(2 * np.pi * 190 * t) * (.5 + .5 * np.sin(2 * np.pi * 11 * t))
    e = np.minimum(t / .08, 1) * np.minimum((L - t) / .15, 1).clip(0, 1); return (x * e).astype(np.float32)
def tap(): n = int(.05 * SR); t = tt(n); return (np.sin(2 * np.pi * 1700 * t) * np.exp(-t * 110) * .6 + np.sin(2 * np.pi * 900 * t) * np.exp(-t * 80)).astype(np.float32)
def scrib(L):  # штрихи маркером: тональное «шкряб»
    n = int(L * SR); t = tt(n); fr = 1900 + 500 * np.sin(2 * np.pi * 13 * t) + 250 * np.sin(2 * np.pi * 31 * t); x = np.sin(np.cumsum(fr) / SR * 2 * np.pi) * (.5 + .5 * np.sin(2 * np.pi * 24 * t)) ** 2
    return (x * np.minimum(t / .02, 1) * np.minimum((L - t) / .03, 1).clip(0, 1)).astype(np.float32)
def whoosh(f0, f1, L): return glide(f0, f1, L, a=L * .4, d=None, harm=0.1) * .8
def ding(m=88, L=.9): n = int(L * SR); t = tt(n); fr = fm(m); return ((np.sin(2 * np.pi * fr * t) + .4 * np.sin(2 * np.pi * fr * 2.76 * t) * np.exp(-t * 6)) * env(n, .002, .35)).astype(np.float32)
def giggle(t0, buf, g=1.0):  # «хи-хи-хи» из быстрых писков
    for k in range(4): put(buf, squeak(900 + 80 * k, 1300 + 120 * k, .09), t0 + k * .1, .8 * g)

sfx = np.zeros(N, dtype=np.float32)
# — часть 1: жена рисует, камера подходит
put(sfx, whoosh(300, 900, .9), 0.2, .22)
for t0, L in ((3.4, .25), (3.8, .3), (4.3, .22), (4.7, .3), (5.2, .25), (5.6, .3), (6.1, .22), (6.5, .3)): put(sfx, scrib(L), t0, .3)
# — склейка на меня
# — стук по столу
for t0 in (8.16, 8.35, 8.52, 8.73): put(sfx, knock(), t0, .9)
# — Стич вылезает, встаёт, пищит
put(sfx, pop(), 9.0, .8); put(sfx, squeak(800, 1700, .25), 9.12, .7); put(sfx, boing(True), 9.4, .6)
put(sfx, thump(), 9.62, .45)
for k in range(5): put(sfx, tap(), 9.75 + k * .17, .45)
put(sfx, roll(1.3), 9.7, .4)
giggle(10.5, sfx, .6) if False else None
put(sfx, squeak(1000, 1900, .3), 10.55, .6)
# — рука поднята, прыжок и пятюня
put(sfx, boing(True), 11.5, .6); put(sfx, whoosh(400, 1400, .22), 11.5, .3)
put(sfx, slap(), 11.9, 1.0); put(sfx, squeak(1100, 2000, .28), 12.0, .7)
giggle(12.35, sfx, .8)
# — подпрыгивания, прыжок на плечо
put(sfx, boing(True), 13.3, .6); put(sfx, whoosh(300, 1500, .5), 13.4, .3)
put(sfx, thump(), 14.15, .55); put(sfx, squeak(900, 1600, .2), 14.2, .8)
giggle(14.55, sfx, .8)
put(sfx, ding(88, 1.0), 15.0, .55); put(sfx, ding(91, 1.0), 15.1, .45)

# — переход между первым и вторым кадром: ролик короче на 0,4 с (вырезаем 7,2–7,6), свайп-звук в самом переходе
CUT0, CUT1 = int(7.2 * SR), int(7.6 * SR)
sfx = np.concatenate([sfx[:CUT0], sfx[CUT1:]]); sfx = np.concatenate([sfx, np.zeros(CUT1 - CUT0, dtype=np.float32)])
put(sfx, whoosh(450, 2000, .45), 7.05, .55)
# — музыка: маримба + бас + вуд-блок, 120 BPM, C–Am–F–G
BPM = 120; B = 60 / BPM
def marimba(m, L=.5, g=1.0): n = int(L * SR); t = tt(n); fr = fm(m); x = np.sin(2 * np.pi * fr * t) + .35 * np.sin(2 * np.pi * fr * 4 * t) * np.exp(-t * 18); return (x * env(n, .002, .22) * g).astype(np.float32)
def pluck(m, L=.35): n = int(L * SR); t = tt(n); fr = fm(m); x = np.sin(2 * np.pi * fr * t) + .3 * np.sin(2 * np.pi * fr * 2 * t); return (x * env(n, .003, .16)).astype(np.float32)
def wood(): n = int(.05 * SR); t = tt(n); return (np.sin(2 * np.pi * 1100 * t) * np.exp(-t * 90)).astype(np.float32)
mus = np.zeros(N, dtype=np.float32)
chords = [(48, (60, 64, 67)), (45, (57, 60, 64)), (53, (60, 65, 69)), (43, (59, 62, 67))]  # бас, аккорд
mel = [  # мелодия по тактам (смещение в долях, нота MIDI)
    [(0, 76), (1, 79), (1.5, 76), (2, 72), (3, 74)], [(0, 72), (1, 76), (1.5, 72), (2, 69), (3, 71)],
    [(0, 77), (1, 76), (1.5, 74), (2, 72), (3, 69)], [(0, 71), (1, 74), (2, 79), (3, 74)]]
bars = int(DUR / (4 * B)) + 2
for bar in range(bars):
    t0 = bar * 4 * B; bs, ch = chords[bar % 4]
    for k in range(4):
        put(mus, pluck(bs if k % 2 == 0 else bs + 7, .32), t0 + k * B, .75)
        put(mus, wood(), t0 + k * B + B / 2, .35)
    for k, d in enumerate((0, .5, 1, 1.5, 2, 2.5, 3, 3.5)):
        put(mus, marimba(ch[k % 3] - 12, .3), t0 + d * B, .22)
    for d, m in mel[bar % 4]: put(mus, marimba(m, .55), t0 + d * B, .7 if bar > 1 else .55)
# громкость: первые 7,6 с (рисование) тише, дальше полная; конец затухает
tm = tt(N); g = np.where(tm < 7.0, .55, 1.0).astype(np.float32); g = np.convolve(g, np.ones(2400) / 2400, 'same')
g *= np.clip((DUR - tm) / 1.2, 0, 1) * np.clip(tm / .4, 0, 1); mus *= g
def save(name, x, peak=.9):
    x = x / max(np.abs(x).max(), 1e-6) * peak; s = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    with wave.open(str(out / name), 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(s.tobytes())
save("sfx.wav", sfx); save("music.wav", mus); print("готово", out)
