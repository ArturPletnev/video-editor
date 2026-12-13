#!/usr/bin/env python3
"""Трек для ролика «коктейли с экрана» (фанк-грув, до минор, электропиано-стабы, бас, щелчки, бокалы): make_music_cocktail.py <выход.wav> [длина_с]
События (секунды выходного ролика) заданы ниже: нарастание к первому коктейлю, «магический» всплеск при вылете, дроп-грув, звон бокалов на передаче и тостах.
Только синтез (без авторских прав), без шума в переходах."""
import sys, wave
import numpy as np
SR = 48000; out = sys.argv[1]; DUR = float(sys.argv[2]) if len(sys.argv) > 2 else 13.1
BPM = 104.17; BEAT = 60 / BPM; N = int((DUR + 0.5) * SR); rng = np.random.default_rng(23)
tt = lambda n: np.arange(n) / SR; f = lambda m: 440 * 2 ** ((m - 69) / 12)
def put(buf, x, t, g=1.0):
    i = int(round(t * SR))
    if i >= len(buf) or i + len(x) <= 0: return
    if i < 0: x = x[-i:]; i = 0
    n = min(len(x), len(buf) - i); buf[i:i + n] += x[:n] * g
def lp(x, cut):
    c = np.broadcast_to(np.asarray(cut, dtype=np.float64), x.shape); y = np.empty_like(x); s = 0.0
    for i in range(len(x)):
        a = 1 - np.exp(-2 * np.pi * c[i] / SR); s += a * (x[i] - s); y[i] = s
    return y
hp = lambda x, c: x - lp(x, c)
env = lambda n, a=.003, dec=.2: np.minimum(tt(n) / a, 1) * np.exp(-tt(n) / dec)
def kick(): n = int(.3 * SR); t = tt(n); ph = np.cumsum(46 + 110 * np.exp(-t * 28)) / SR; return (np.sin(2 * np.pi * ph) * np.exp(-t * 9)).astype(np.float32)
def clap(): n = int(.22 * SR); t = tt(n); x = hp(rng.standard_normal(n), 1300); e = sum((t > k) * np.exp(-np.clip(t - k, 0, None) * 28) for k in (0, .011, .022)) * .6; return (x * e * .45).astype(np.float32)
def hat(): n = int(.04 * SR); return (hp(rng.standard_normal(n), 7000) * np.exp(-tt(n) * 90)).astype(np.float32)
def snap(): n = int(.06 * SR); t = tt(n); return (hp(rng.standard_normal(n), 2500) * np.exp(-t * 70) * np.sin(2 * np.pi * 1800 * t) ** 2).astype(np.float32)
def rhodes(m, L=.6, vel=1.0):
    n = int(L * SR); t = tt(n); fr = f(m); I = 1.5 * vel * np.exp(-t * 5); x = np.sin(2 * np.pi * fr * t + I * np.sin(2 * np.pi * fr * t))
    return (x * env(n, .002, .35)).astype(np.float32)
def bass(m, L=.28):
    n = int(L * SR); t = tt(n); fr = f(m); saw = 2 * ((fr * t) % 1) - 1
    return ((np.sin(2 * np.pi * fr * t) + .45 * lp(saw.astype(np.float64), 420 * np.exp(-t * 9) + 150)) * np.minimum(t / .004, 1) * np.exp(-t * 4.5)).astype(np.float32)
def bell(m, L=.7):
    n = int(L * SR); t = tt(n); fr = f(m); return ((np.sin(2 * np.pi * fr * t) + .5 * np.sin(2 * np.pi * fr * 2.76 * t) * np.exp(-t * 6) + .3 * np.sin(2 * np.pi * fr * 5.4 * t) * np.exp(-t * 10)) * env(n, .001, .3)).astype(np.float32)
def clink(): n = int(1.0 * SR); t = tt(n); return ((np.sin(2 * np.pi * 3136 * t) + .7 * np.sin(2 * np.pi * 4186 * t) + .5 * np.sin(2 * np.pi * 5588 * t)) * env(n, .001, .2) * .5).astype(np.float32)
def boom(): n = int(.9 * SR); t = tt(n); ph = np.cumsum(55 + 85 * np.exp(-t * 14)) / SR; return (np.sin(2 * np.pi * ph) * np.exp(-t * 3.2)).astype(np.float32)
def riser(L): n = int(L * SR); t = tt(n); fr = 240 * 2 ** (t / L * 3.4); ph = np.cumsum(fr) / SR; return ((np.sin(2 * np.pi * ph) + .4 * np.sin(4 * np.pi * ph)) * (t / L) ** 2 * .45).astype(np.float32)
def swish(L, up=True): n = int(L * SR); t = tt(n) / L; fr = 300 * (2400 / 300) ** (t if up else 1 - t); ph = np.cumsum(fr) / SR; return (np.sin(2 * np.pi * ph) * np.sin(np.pi * t) ** 2 * .4).astype(np.float32)
K, C, H, SN = kick(), clap(), hat(), snap()
chords = [(36, [63, 67, 70, 74]), (41, [60, 65, 68, 72]), (44, [60, 63, 67, 71]), (43, [59, 62, 65, 68])]    # Cm7 Fm7 Abmaj7 G7
music = np.zeros(N, np.float32); sfx = np.zeros(N, np.float32); duck = []
DROP = 10 * BEAT                                                      # 5.76 с: вылет бокала, начало грува
t = 0.0; bi = 0
while t < DUR:
    bar = bi // 4; q = bi % 4; root, tri = chords[bar % 4]; groove = t >= DROP - 1e-6; intro = t < DROP
    if intro:                                                          # любопытная заводка: щелчки, бас, лёгкий хэт
        if q in (1, 3): put(music, SN, t, .5)
        put(music, H, t + BEAT / 2, .08)
        if q == 0: put(music, bass(root + 12, BEAT * .4), t, .4); put(music, rhodes(tri[0], .5, .6), t + BEAT * .5, .10)
        if q == 2: put(music, bass(root + 12, BEAT * .4), t + BEAT * .5, .35)
    else:                                                              # грув: бочка, клэп, хэты, бас-синкопа, стабы
        put(music, K, t, .95); duck.append(t)
        if q in (1, 3): put(music, C, t, .5)
        put(music, H, t + BEAT / 2, .14); put(music, H, t + BEAT * .75, .06)
        for off, g in ((0, .55), (.75, .4), (1.5, .45), (2.5, .5)): put(music, bass(root + (12 if off == 1.5 else 0), BEAT * .4), t + off * BEAT, g)
        if q in (0, 2):
            for off in (0, .75, 1.5):
                for j, m in enumerate(tri): put(music, rhodes(m, .5, .9 if off == 0 else .6), t + off * BEAT + j * .006, .13 if off == 0 else .09)
    t += BEAT; bi += 1
# события (сек): нарастание, всплеск, передача, второй вылет, тосты
put(sfx, riser(1.2), DROP - 1.2, .55); put(sfx, boom(), DROP, .9); put(sfx, swish(.4), DROP - .5, .5)
for k, m in enumerate((84, 88, 91, 96, 100)): put(sfx, bell(m, .8), DROP - .15 + k * .07, .22)              # магический всплеск
put(sfx, clink(), 7.4, .5)                                                                                    # передача девушке
put(sfx, riser(.6), 8.1, .35); put(sfx, swish(.35), 8.3, .45)
for k, m in enumerate((88, 93, 97, 100)): put(sfx, bell(m, .7), 8.85 + k * .06, .2)                          # второй вылет (мартинка)
put(sfx, clink(), 9.9, .45); put(sfx, clink(), 11.0, .6); put(sfx, clink(), 12.0, .5)
put(music, rhodes(60, 1.8, 1.0), DUR - 1.6, .2); put(music, rhodes(63, 1.8, 1.0), DUR - 1.6, .16); put(music, rhodes(67, 1.8, 1.0), DUR - 1.6, .16)
gain = np.ones(N, np.float32)
for t0 in duck:
    i = int(t0 * SR); m = min(int(.22 * SR), N - i)
    if m > 0: gain[i:i + m] = np.minimum(gain[i:i + m], 1 - .5 * np.exp(-tt(m) / .09))
kl = np.zeros(N, np.float32)
for t0 in duck: put(kl, K, t0, .95)
music = (music - kl) * gain + kl; music = np.tanh(music * 1.2); music /= max(np.abs(music).max(), 1e-6); music *= .8
fo = int(1.2 * SR); music[-fo:] *= np.linspace(1, 0, fo) ** 1.5
mix = np.tanh(music * .9 + np.tanh(sfx * .9) * .8)
with wave.open(out, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(np.stack([mix, mix], 1), -1, 1) * 32767).astype(np.int16).tobytes())
print(out, f"{N / SR:.1f} с, {BPM} BPM")
