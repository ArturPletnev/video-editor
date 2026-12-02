#!/usr/bin/env python3
"""Подготовка голоса с телефона: clean_voice.py <запись> <выход.wav> [--polish]
ПО УМОЛЧАНИЮ только срез гула ниже 70 Гц (голос остаётся своим). --polish: шумодав, де-эссер, EQ, компрессия — на слух даёт «водянистый ИИ-оттенок», использовать только если шум реально мешает.
Полная цепочка --polish:
Цепочка: срез низов -> мягкий шумодав -> де-эссер -> EQ (тепло, присутствие, воздух) -> компрессия -> лимитер.
Шумодав умеренный: телефонные записи в тихой комнате уже чистые, сильный шумодав даёт «водянистый» голос."""
import argparse, subprocess
ap = argparse.ArgumentParser(); ap.add_argument("inp"); ap.add_argument("out"); ap.add_argument("--nr", type=float, default=10); ap.add_argument("--polish", action="store_true", help="тяжёлая обработка (шумодав, де-эссер, EQ, компрессия): может дать «синтетический» оттенок"); a = ap.parse_args()
chain = "highpass=f=70" if not a.polish else ",".join([
    "highpass=f=75", f"afftdn=nr={a.nr}:nf=-45:tn=1",
    "deesser=i=0.4:m=0.5:f=0.5",
    "equalizer=f=120:t=q:w=1:g=2.0", "equalizer=f=280:t=q:w=1.2:g=-2.0",
    "equalizer=f=3200:t=q:w=1.1:g=3.0", "equalizer=f=8500:t=q:w=0.8:g=1.5",
    "acompressor=threshold=-26dB:ratio=3.2:attack=6:release=90:makeup=6",
    "alimiter=limit=0.8",
])
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", a.inp, "-vn", "-af", chain, "-ar", "48000", "-ac", "1", a.out], check=True)
print("ok", a.out)
