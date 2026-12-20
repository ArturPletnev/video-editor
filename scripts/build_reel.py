#!/usr/bin/env python3
"""Риилс из видео 540x960 на музыку 124 BPM: build_reel.py -> output/reel3.mp4. Кадры: стабилизация vidstab, lanczos x2, шумодав, цвет, резкость."""
import pathlib, subprocess, sys
root = pathlib.Path(__file__).resolve().parent.parent; I = root / "input/inbox"; W = root / "projects/r3"; (W / "seg").mkdir(exist_ok=True, parents=True)
BPM = 124; B = 60 / BPM; FPS = 30
S = lambda n: f"MOV_20261220_{n}.mp4"
# (доля начала, длина в долях, источник, ss, переход на входе)
SH = [(4, 4, "142506_669", 0.5), (8, 2, "142507_866", 27.0), (10, 2, "142509_832", 4.0), (12, 4, "142506_694", 8.0), (16, 2, "142507_866", 38.0),
      (18, 2, "142508_758", 3.0), (20, 4, "142509_832", 9.0), (24, 2, "142506_528", 5.0), (26, 2, "142506_669", 7.0), (28, 4, "142510_656", 12.0),
      (32, 2, "142507_866", 50.0), (34, 2, "142506_527", 10.0), (36, 4, "142508_758", 8.0), (40, 2, "142506_669", 10.0), (42, 4, "142509_832", 12.0),
      (46, 2, "142504_455", 3.0), (48, 6, "142507_866", 66.0)]
TR = ["zoomin", "slideleft", "fade", "wipeleft", "fade", "slideup", "circleopen", "fade", "slideright", "fade", "wiperight", "fade", "zoomin", "fade", "slideleft", "fade", "zoomin"]
D = .12; END_BEAT = 54
def run(*a):
    r = subprocess.run(a, capture_output=True, text=True)
    if r.returncode: print(r.stderr[-1500:]); sys.exit(1)
def seg(src, ss, dur, idx):
    out = W / "seg" / f"s{idx}.mp4"; trf = W / "seg" / f"s{idx}.trf"; f_ = str(I / S(src))
    if out.exists(): return out
    pre = "scale=1080:1920:flags=lanczos"
    run("ffmpeg", "-y", "-loglevel", "error", "-ss", str(ss), "-t", f"{dur:.3f}", "-i", f_, "-vf", f"{pre},vidstabdetect=shakiness=5:accuracy=15:result={trf}", "-an", "-f", "null", "-")
    vf = (f"{pre},vidstabtransform=input={trf}:smoothing=8:zoom=2:optzoom=0,fps={FPS},hqdn3d=2.5:2:4:4,"
          "eq=contrast=1.08:saturation=1.18:gamma=0.97,unsharp=5:5:0.7:5:5:0.0,cas=0.4,format=yuv420p")
    run("ffmpeg", "-y", "-loglevel", "error", "-ss", str(ss), "-t", f"{dur:.3f}", "-i", f_, "-an", "-vf", vf, "-c:v", "libx264", "-crf", "15", "-preset", "veryfast", str(out))
    return out
segs = [(0, 4, str(root / "output/w2_logo.mp4"))]
for i, (b0, n, src, ss) in enumerate(SH):
    nxt = SH[i + 1][0] if i + 1 < len(SH) else END_BEAT
    segs.append((b0, nxt - b0, seg(src, ss, (nxt - b0) * B + D + .05, i)))
segs.append((END_BEAT, 8, str(root / "output/w2_end.mp4")))
files = [str(s[2]) for s in segs]; ins = []
for f_ in files: ins += ["-i", f_]
fc = [f"[{i}:v]setpts=PTS-STARTPTS,fps={FPS},scale=1080:1920,setsar=1,settb=1/30000[s{i}]" for i in range(len(files))]
cur = "s0"
for i in range(1, len(files)):
    t = TR[(i - 1) % len(TR)] if 1 < i < len(files) - 1 else "fade"
    fc.append(f"[{cur}][s{i}]xfade=transition={t}:duration={D}:offset={segs[i][0] * B - D / 2:.3f}[x{i}]"); cur = f"x{i}"
total = END_BEAT * B + 4.1
fc.append(f"[{cur}]format=yuv420p[vo]"); (W / "reel.filter").write_text(";\n".join(fc))
cuts = [s[0] for s in segs[1:]]
run(str(root / ".venv/bin/python"), str(root / "scripts/make_music_reel.py"), str(round(total / B + .5)), str(W / "music.wav"), str(cuts))
run("ffmpeg", "-y", "-loglevel", "error", *ins, "-i", str(W / "music.wav"), "-filter_complex_script", str(W / "reel.filter"), "-map", "[vo]", "-map", f"{len(files)}:a",
    "-af", f"loudnorm=I=-14:TP=-1.5:LRA=11,afade=t=out:st={total - 1.3:.2f}:d=1.3", "-t", f"{total:.2f}", "-c:v", "libx264", "-crf", "17", "-preset", "veryfast", "-profile:v", "high",
    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(root / "output/reel3.mp4"))
print("ГОТОВО", round(total, 2))
