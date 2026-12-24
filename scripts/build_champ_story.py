#!/usr/bin/env python3
"""Сторис «пирамида шампанского»: нарезка из одного исходника, переходы на долях, замедление финала, музыка + тональные свайпы.
Запуск: python scripts/build_champ_story.py <исходник> <папка_проекта> <выход.mp4>"""
import sys, subprocess, pathlib, wave
import numpy as np
SRC, PRJ, OUT = sys.argv[1], pathlib.Path(sys.argv[2]), sys.argv[3]
PRJ.mkdir(parents=True, exist_ok=True)
T = 0.2
# (начало, конец, скорость, переход в следующий)
SEG = [(5.8, 7.6, 1, "zoomin"), (1.6, 3.6, 1, "slideleft"), (3.8, 5.6, 1, "fade"), (0.0, 2.0, 1, "wipeleft"),
       (7.6, 8.8, 1, "slideright"), (8.8, 11.0, 1, "circleopen"), (11.0, 13.5, 0.5, None)]
dur = [(b - a) / s for a, b, s, _ in SEG]
parts, offs, acc = [], [], 0.0
segf = []
for i, (a, b, s, tr) in enumerate(SEG):
    f = f"setpts=(PTS-STARTPTS)/{s}"
    if s < 1: f += ",minterpolate=fps=30:mi_mode=blend"
    f += ",scale=1080:1920,fps=30,settb=AVTB,setsar=1,format=yuv420p"
    sf = PRJ / f"seg{i}.mp4"; segf.append(sf)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(a), "-t", str(b - a), "-i", SRC, "-an", "-vf", f, "-c:v", "libx264", "-crf", "12", "-preset", "fast", str(sf)], check=True)
    parts.append(f"[{i+2}:v]null[s{i}]")
cur = "s0"; t = dur[0]
for i in range(1, len(SEG)):
    off = t - T; offs.append(off)  # t = длина накопленного потока
    parts.append(f"[{cur}][s{i}]xfade=transition={SEG[i-1][3]}:duration={T}:offset={off:.3f}[x{i}]"); cur = f"x{i}"; t = t + dur[i] - T
TOTAL = t
parts.append(f"[{cur}]hqdn3d=1.5:1.5:4:4,eq=gamma=1.05:saturation=1.06,unsharp=5:5:0.4:5:5:0.0,fade=t=in:d=0.2,fade=t=out:st={TOTAL-0.6:.2f}:d=0.6,format=yuv420p[v]")
# звук: музыка (мультяшная, 100 BPM) + тональные свайпы на переходах
h = pathlib.Path(__file__).with_name("make_stitch3_audio.py").read_text()
sys.argv = ["x", str(PRJ), f"{TOTAL:.2f}"]
head = h.split("# музыка")[0]; ns = {}; exec(head, ns)
tail = "# музыка" + h.split("# музыка")[1].split("# звуки")[0]; exec(tail, ns)
sfx = np.zeros(ns["N"], dtype=np.float32)
for o in offs: ns["put"](sfx, ns["whoosh"](400, 1800, .3), o - .05, .45)
ns["put"](sfx, ns["boing"](False), TOTAL - 5.0 + 0.0, 0.0)
mus = ns["music"]
mix = mus[:int(TOTAL * 48000)] * .7 + sfx[:int(TOTAL * 48000)]
mix = mix / max(1e-9, np.abs(mix).max()) * .9
with wave.open(str(PRJ / "mix.wav"), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000); w.writeframes((mix * 32767).astype(np.int16).tobytes())
fc = ";".join(parts)
(PRJ / "fc.txt").write_text(fc)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", SRC, "-i", str(PRJ / "mix.wav")] + sum([["-i", str(x)] for x in segf], []) + ["-filter_complex_script", str(PRJ / "fc.txt"),
    "-af", f"afade=t=in:d=0.2,afade=t=out:st={TOTAL-1.0:.2f}:d=1.0,loudnorm=I=-14:TP=-1.5:LRA=11", "-map", "[v]", "-map", "1:a",
    "-t", f"{TOTAL:.2f}", "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", OUT], check=True)
print("ГОТОВО", round(TOTAL, 2), "с, переходы:", [round(o, 2) for o in offs])
