#!/usr/bin/env python3
"""Три варианта ролика «день с мероприятием»: build_day.py v1|v2|v3 -> output/w2_<v>.mp4
v1 «Сутки по часам» (часы на экране, тики), v2 «Склейки по цвету» (растворения, пузырьки), v3 «Голос за кадром» (стук по склейкам).
Предварительные куски кешируются в projects/w2/seg (H.264 1080x1920 30 fps), без звука; звук собирается numpy и сводится loudnorm."""
import json, pathlib, subprocess, sys, wave
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import day_audio as A
root = pathlib.Path(__file__).resolve().parent.parent; I = root / "input/inbox"; W = root / "projects/w2"; (W / "seg").mkdir(exist_ok=True, parents=True)
SRC = {"head": "20261218_001633.mp4", "sklad": "20261218_134542.mp4", "car": "20261218_143713.mp4", "brick": "20261218_145301.mp4",
       "tree": "20261218_150618.mp4", "night": "20261218_163441.mp4", "green": "20261218_183708.mp4"}
GRADE = {"night": "eq=gamma=1.12:saturation=1.1", "green": "eq=gamma=1.08:saturation=1.1", "sklad": "eq=gamma=1.1:saturation=1.1"}
def sh(*a):
    r = subprocess.run(a, capture_output=True, text=True)
    if r.returncode: print(r.stderr[-1500:]); sys.exit(1)
def pre(name, ss, dur):
    """Кусок из исходника -> H.264 1080x1920 30 fps, без звука"""
    out = W / "seg" / f"{name}_{ss}_{dur}.mp4"
    if not out.exists():
        vf = "scale=1080:1920:flags=lanczos,setsar=1,fps=30," + (GRADE[name] + "," if name in GRADE else "") + "format=yuv420p"
        sh("ffmpeg", "-y", "-loglevel", "error", "-ss", str(ss), "-t", str(dur), "-i", str(I / SRC[name]), "-an", "-vf", vf, "-c:v", "libx264", "-crf", "14", "-preset", "ultrafast", str(out))
    return out
def voice(ss, dur):
    out = W / f"voice_{ss}_{dur}.wav"
    sh("ffmpeg", "-y", "-loglevel", "error", "-ss", str(ss), "-t", str(dur), "-i", str(I / SRC["head"]), "-vn", "-ac", "1", "-ar", "48000", "-af", "highpass=f=70", str(out))
    w = wave.open(str(out)); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    return x * (0.7 / max(np.abs(x).max(), 1e-6))

# сегменты: (источник, ss, длительность, переход на входе: ("cut"|"fade", длит.), часы в минутах или None)
H = 60 * 25
V = {
 "v1": dict(style="lofi", sfx="tick", segs=[
    ("logo", 0, 2.2, ("cut", .04), None), ("head", 0, 6.0, ("cut", .04), 60), ("sklad", 8.5, 3.0, ("cut", .04), 13 * 60 + 45),
    ("car", .3, 3.0, ("cut", .04), 14 * 60 + 37), ("brick", 3.0, 2.6, ("cut", .04), 14 * 60 + 53), ("tree", 2.6, 4.0, ("cut", .04), 15 * 60 + 6),
    ("night", .3, 3.2, ("cut", .04), 16 * 60 + 34), ("green", 1.0, 3.6, ("cut", .04), 18 * 60 + 37), ("head", 6.0, 6.26, ("cut", .04), H), ("end", 0, 4.1, ("cut", .04), None)],
    voices=[(1, 0, 6.0), (8, 6.0, 5.5)], clock=True),
 "v2": dict(style="warm", sfx="pop", segs=[
    ("logo", 0, 2.2, ("cut", .04), None), ("head", 0, 6.0, ("cut", .04), None), ("car", .3, 3.6, ("fade", .7), None),
    ("brick", 3.0, 3.0, ("fade", .7), None), ("tree", 2.6, 4.4, ("fade", .7), None), ("night", .3, 3.6, ("fade", .7), None),
    ("green", 1.0, 4.0, ("fade", .7), None), ("head", 6.0, 6.26, ("fade", .5), None), ("end", 0, 4.1, ("cut", .04), None)],
    voices=[(1, 0, 6.0), (8, 6.0, 5.5)], clock=False),
 "v3": dict(style="lofi", sfx="knock", segs=[
    ("logo", 0, 2.2, ("cut", .04), None), ("head", 0, 3.4, ("cut", .04), None), ("sklad", 8.5, 1.7, ("cut", .04), None),
    ("car", .3, 1.7, ("cut", .04), None), ("brick", 3.0, 1.6, ("cut", .04), None), ("tree", 2.6, 1.7, ("cut", .04), None),
    ("night", .3, 1.7, ("cut", .04), None), ("green", 1.0, 4.4, ("cut", .04), None), ("tree", 6.0, 2.0, ("cut", .04), None),
    ("head", 11.26, 1.0, ("cut", .04), None), ("end", 0, 4.1, ("cut", .04), None)],
    voices=[(1, 0, 11.5)], clock=False),
}
v = sys.argv[1]; cfg = V[v]; segs = cfg["segs"]
files = [W.parent.parent / "output" / ("w2_logo.mp4" if s[0] == "logo" else "w2_end.mp4") if s[0] in ("logo", "end") else pre(s[0], s[1], s[2]) for s in segs]
# время начала каждого сегмента
O = [0.0]
for i in range(1, len(segs)): O.append(O[-1] + segs[i - 1][2] - segs[i][3][1])
TOTAL = O[-1] + segs[-1][2]
print(v, "длительность", round(TOTAL, 2))
# --- видео ---
fc = []; ins = []
for f_ in files: ins += ["-i", str(f_)]
for i in range(len(files)): fc.append(f"[{i}:v]setpts=PTS-STARTPTS,fps=30,settb=1/30000[s{i}]")
cur = "s0"
for i in range(1, len(segs)):
    kind, d = segs[i][3]
    fc.append(f"[{cur}][s{i}]xfade=transition=fade:duration={d}:offset={O[i]:.3f}[x{i}]"); cur = f"x{i}"
if cfg["clock"]:
    ci = [i for i, s in enumerate(segs) if s[4] is not None]
    expr = f"st(1,{segs[ci[0]][4]});"
    for a, b in zip(ci, ci[1:]):
        expr += f"st(0,clip((t-{O[b]:.3f})/0.7,0,1));st(1,ld(1)+ld(0)*ld(0)*(3-2*ld(0))*{segs[b][4] - segs[a][4]});"
    expr += "ld(1)"
    hh = f"%{{eif\\:mod(floor(({expr})/60),24)\\:d\\:2}}"; mm = f"%{{eif\\:mod(floor({expr}),60)\\:d\\:2}}"
    a0, b0 = O[ci[0]] + .1, O[ci[-1]] + segs[ci[-1]][2] - .1
    fc.append(f"[{cur}]drawtext=fontfile=/usr/share/fonts/truetype/noto/NotoSansMono-ExtraBold.ttf:text='{hh}\\:{mm}':fontsize=150:fontcolor=white:x=(w-text_w)/2:y=300:box=1:boxcolor=black@0.4:boxborderw=26:enable='between(t,{a0:.2f},{b0:.2f})'[vo]")
else:
    fc.append(f"[{cur}]null[vo]")
(W / f"{v}.filter").write_text(";\n".join(fc))
# --- звук ---
SR = A.SR; N = int((TOTAL + .3) * SR)
mus = np.zeros(N, np.float32); m = A.music(cfg["style"], TOTAL, seed={"v1": 3, "v2": 5, "v3": 7}[v]); mus[:len(m)] = m
vox = np.zeros(N, np.float32)
for si, ss, d in cfg["voices"]:
    x = voice(ss, d); A.put(vox, x, O[si])
# приглушение музыки под голосом
win = int(.05 * SR); env = np.sqrt(np.convolve(vox ** 2, np.ones(win) / win, "same")); gate = np.clip(env / .02, 0, 1)
gate = np.convolve(gate, np.ones(int(.25 * SR)) / int(.25 * SR), "same"); mus *= (1 - .68 * gate)
sfx = np.zeros(N, np.float32)
kind = cfg["sfx"]
for i in range(1, len(segs)):
    t = O[i]
    if kind == "tick":
        if segs[i][4] is not None and segs[i - 1][4] is not None and i > 1 or (segs[i][4] is not None):
            for k in range(12): A.put(sfx, A.tick(), t + k * .05, .5)
            A.put(sfx, A.tock(), t + .72, .7)
        else: A.put(sfx, A.click(), t, .6)
    elif kind == "pop": A.put(sfx, A.pop(380 + 60 * (i % 4)), t + .15, .8); A.put(sfx, A.chime(), t + .35, .5)
    else: A.put(sfx, A.knock(), t, .9); A.put(sfx, A.click(), t + .02, .5)
mix = np.tanh(mus * .75 + vox * 1.0 + sfx * .6)
A.save(W / f"{v}.wav", mix)
sh("ffmpeg", "-y", "-loglevel", "error", *ins, "-i", str(W / f"{v}.wav"), "-filter_complex_script", str(W / f"{v}.filter"),
   "-filter_complex_script", "/dev/null") if False else None
cmd = ["ffmpeg", "-y", "-loglevel", "error", *ins, "-i", str(W / f"{v}.wav"), "-filter_complex_script", str(W / f"{v}.filter"),
       "-map", "[vo]", "-map", f"{len(files)}:a", "-af", f"loudnorm=I=-14:TP=-1.5:LRA=11,afade=t=out:st={TOTAL - 1.2:.2f}:d=1.2",
       "-t", f"{TOTAL:.2f}", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-profile:v", "high", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(root / "output" / f"w2_{v}.mp4")]
sh(*cmd); print("ГОТОВО", v)
