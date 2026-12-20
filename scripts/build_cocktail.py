#!/usr/bin/env python3
"""Ролик «кульминация с коктейлями» (клипы 20261220_1706xx, 1080p): лестница, зал, ёлка, коктейли; 108 BPM. логотип-заставка и финал с номером, без надписей на кадрах; -> output/cocktail.mp4"""
import pathlib, subprocess, sys
root = pathlib.Path(__file__).resolve().parent.parent; I = root / "input/inbox"; W = root / "projects/c4"; (W / "seg").mkdir(exist_ok=True, parents=True)
B = 60 / 108; FPS = 30; D = .3; END = 33
# (доля начала, источник, ss, переход на входе)
SH = [(4, "170615", 0.0, "fade"), (9, "170629", 0.3, "slideleft"), (13, "170639", 0.6, "smoothup"), (20, "170653", 0.0, "circleopen")]
def run(*a):
    r = subprocess.run(a, capture_output=True, text=True)
    if r.returncode: print(r.stderr[-1500:]); sys.exit(1)
def seg(i, src, ss, dur):
    out = W / "seg" / f"s{i}.mp4"; trf = W / "seg" / f"s{i}.trf"; f_ = str(I / f"20261220_{src}.mp4")
    pre = "scale=1080:1920:flags=lanczos"
    run("ffmpeg", "-y", "-loglevel", "error", "-ss", str(ss), "-t", f"{dur:.3f}", "-i", f_, "-vf", f"{pre},vidstabdetect=shakiness=4:accuracy=15:result={trf}", "-an", "-f", "null", "-")
    vf = (f"{pre},vidstabtransform=input={trf}:smoothing=10:zoom=2:optzoom=0,fps={FPS},hqdn3d=1.5:1.2:3:3,"
          "eq=contrast=1.06:saturation=1.12:gamma=0.95,unsharp=5:5:0.5:5:5:0.0,format=yuv420p")
    run("ffmpeg", "-y", "-loglevel", "error", "-ss", str(ss), "-t", f"{dur:.3f}", "-i", f_, "-an", "-vf", vf, "-c:v", "libx264", "-crf", "15", "-preset", "veryfast", str(out))
    return out
segs = [(0, "fade", str(root / "output/w2_logo.mp4"))]
for i, (b0, src, ss, tr) in enumerate(SH):
    nxt = SH[i + 1][0] if i + 1 < len(SH) else END
    segs.append((b0, tr, str(seg(i, src, ss, (nxt - b0) * B + D + .05))))
segs.append((END, "fade", str(root / "output/w2_end.mp4")))
ins = []; fc = []
for i, s in enumerate(segs):
    ins += ["-i", s[2]]; fc.append(f"[{i}:v]setpts=PTS-STARTPTS,fps={FPS},scale=1080:1920,setsar=1,settb=1/30000[s{i}]")
cur = "s0"
for i in range(1, len(segs)):
    fc.append(f"[{cur}][s{i}]xfade=transition={segs[i][1]}:duration={D}:offset={segs[i][0] * B - D / 2:.3f}[x{i}]"); cur = f"x{i}"
total = END * B + 4.1
fc.append(f"[{cur}]format=yuv420p[vo]"); (W / "c.filter").write_text(";\n".join(fc))
cuts = [s[0] for s in segs[1:]]
run(str(root / ".venv/bin/python"), str(root / "scripts/make_music_cocktail.py"), str(round(total / B + .5)), str(W / "music.wav"), str(cuts))
n = len(segs)
run("ffmpeg", "-y", "-loglevel", "error", *ins, "-i", str(W / "music.wav"), "-filter_complex_script", str(W / "c.filter"), "-map", "[vo]", "-map", f"{n}:a",
    "-af", f"loudnorm=I=-14:TP=-1.5:LRA=11,afade=t=out:st={total - 1.3:.2f}:d=1.3", "-t", f"{total:.2f}", "-c:v", "libx264", "-crf", "17", "-preset", "veryfast", "-profile:v", "high",
    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(root / "output/cocktail.mp4"))
print("ГОТОВО", round(total, 2))
