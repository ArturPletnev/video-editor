#!/usr/bin/env python3
"""Клипы для композиции Trip: trip_clips.py <проект>. Каждый план -> templates/public/trip/NN.mp4 (1080x1920, 30 fps, с запасом на переход).
shots.json: shots[{beat,n,src,ss,grade,tr}], sources, dir, bpm. Кроп 9:16 по центру, лёгкий шумодав и резкость, grade — ffmpeg-фильтр цвета."""
import json, pathlib, subprocess, sys
root = pathlib.Path(__file__).resolve().parent.parent
d = root / "projects" / sys.argv[1]; cfg = json.load(open(d / "shots.json")); FPS = cfg.get("fps", 30); B = 60 / cfg["bpm"]
out = root / "templates/public/trip"; out.mkdir(parents=True, exist_ok=True)
src_dir = (root / cfg["dir"]).resolve(); PAD = 0.5
for i, s in enumerate(cfg["shots"]):
    dur = s["n"] * B + PAD
    vf = (f"fps={FPS},scale=1080:1920:flags=lanczos:force_original_aspect_ratio=increase,crop=1080:1920,hqdn3d=2:2:3:3,"
          + (s["grade"] + "," if s.get("grade") else "") + "cas=0.35")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-ss", str(s["ss"]), "-t", f"{dur:.3f}", "-i", str(src_dir / cfg["sources"][s["src"]]), "-an", "-vf", vf,
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-pix_fmt", "yuv420p", "-r", str(FPS), str(out / f"{i:02d}.mp4")]
    subprocess.run(cmd, check=True); print(i, s["src"], s["ss"], f"{dur:.2f}s")
