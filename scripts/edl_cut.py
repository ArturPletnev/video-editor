#!/usr/bin/env python3
"""Нарезка по EDL: edl_cut.py <проект> <вход.mp4> 
Пишет templates/public/cut.mp4 (без звука), projects/<p>/voice.wav (звук, 48 кГц) и projects/<p>/map.json
(соответствие исходного времени выходному). Сегменты: s,e — секунды исходника; rate — ускорение; mute — тишина."""
import json, pathlib, subprocess, sys
root = pathlib.Path(__file__).resolve().parent.parent
proj, src = sys.argv[1], sys.argv[2]
d = root / "projects" / proj
edl = json.load(open(d / "edl.json"))
FADE = 0.008
v, a, segs, t = [], [], [], 0.0
for i, g in enumerate(edl["segments"]):
    s, e, r = g["s"], g["e"], g.get("rate", 1.0)
    dur = (e - s) / r
    v.append(f"[0:v]trim={s}:{e},setpts=(PTS-STARTPTS)/{r},fps=30[v{i}]")
    if g.get("mute"):
        a.append(f"anullsrc=r=48000:cl=stereo,atrim=duration={dur:.4f},asetpts=PTS-STARTPTS[a{i}]")
    else:
        a.append(f"[0:a]atrim={s}:{e},asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,"
                 f"afade=t=in:d={FADE},afade=t=out:st={max(dur-FADE,0):.4f}:d={FADE}[a{i}]")
    segs.append({**g, "rate": r, "out_start": round(t, 4), "out_end": round(t + dur, 4)})
    t += dur
n = len(segs)
fc = ";".join(v + a) + ";" + "".join(f"[v{i}][a{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[v][a]"
out = root / "templates/public/cut.mp4"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-filter_complex", fc,
                "-map", "[v]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-pix_fmt", "yuv420p", str(out),
                "-map", "[a]", "-c:a", "pcm_s16le", str(d / "voice.wav")], check=True)
json.dump({"duration": round(t, 4), "segments": segs, "overlays": edl.get("overlays", {})}, open(d / "map.json", "w"), ensure_ascii=False, indent=1)
print(f"{n} сегментов, {t:.2f} с -> {out}")
