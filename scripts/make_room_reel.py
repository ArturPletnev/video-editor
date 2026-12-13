#!/usr/bin/env python3
"""Рилс «комната день/ночь»: make_room_reel.py <v1|v2> <песня.m4a> [--music-start СЕК] -> output/room_<v>.mp4
Нужны projects/room/{day_final,night_final}.mp4 (window_fx.py) и input/ai/bridge_day_night.mp4 (ai_video.py i2v с первым/последним кадром).
v1: день -> ИИ-переход «закат» -> ночь. v2: шторка, затем чередование день/ночь по долям на общем ходе камеры, вспышка на стыках, на выходе белая вспышка для петли."""
import argparse, pathlib, subprocess, sys
root = pathlib.Path(__file__).resolve().parent.parent; R = root / "projects/room"
ap = argparse.ArgumentParser(); ap.add_argument("variant", choices=["v1", "v2"]); ap.add_argument("song"); ap.add_argument("--music-start", type=float, default=22.97)
ap.add_argument("--bpm", type=float, default=95.1); ap.add_argument("--night-off", type=float, default=0.5); a = ap.parse_args()
B = 60 / a.bpm; DAY, NIGHT, BR = R / "day_final.mp4", R / "night_final.mp4", root / "input/ai/bridge_day_night.mp4"
tmp = R / f"seg_{a.variant}"; tmp.mkdir(exist_ok=True)
def seg(name, src, ss, dur, flash=True, scale=False):
    out = tmp / f"{name}.mp4"; vf = "setpts=PTS-STARTPTS" + (",scale=1080:1920:flags=lanczos,unsharp=5:5:0.6" if scale else "") + (",fade=t=in:st=0:d=0.1:color=white" if flash else "")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{ss:.3f}", "-t", f"{dur:.3f}", "-i", str(src), "-an", "-vf", vf + ",fps=30,format=yuv420p", "-c:v", "libx264", "-crf", "14", "-preset", "medium", str(out)], check=True); return out
dst = root / f"output/room_{a.variant}.mp4"; dst.parent.mkdir(exist_ok=True); video = tmp / "video.mp4"
if a.variant == "v1":
    d_end = 6.94; b_len = 3.0; n_ss, n_len = 5.9, 4.1; X = 0.2
    d = seg("d", DAY, 0, d_end, False); b = seg("b", BR, 0, b_len, False, True); n = seg("n", NIGHT, n_ss, n_len, False)
    o1 = d_end - X; o2 = o1 + b_len - X
    fc = f"[0:v][1:v]xfade=transition=fade:duration={X}:offset={o1}[x];[x][2:v]xfade=transition=fade:duration={X}:offset={o2}[o]"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(d), "-i", str(b), "-i", str(n), "-filter_complex", fc, "-map", "[o]", "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p", str(video)], check=True)
    total = d_end + b_len + n_len - 2 * X; fade_end = "black"
else:
    parts = [seg("c", DAY, 0, 2 * B, False)]; p = 2 * B; k = 0
    for L, cnt in ((B, 6), (B / 2, 6)):                     # медленная, затем быстрая череда
        for _ in range(cnt):
            day = k % 2 == 0; parts.append(seg(f"s{k}", DAY if day else NIGHT, p if day else p - a.night_off, L)); p += L; k += 1
    parts.append(seg("end", NIGHT, p - a.night_off, 3.6, True))
    (tmp / "list.txt").write_text("".join(f"file '{x}'\n" for x in parts))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(tmp / "list.txt"), "-c", "copy", str(video)], check=True)
    total = 2 * B + 6 * B + 6 * B / 2 + 3.6; fade_end = "white"
fo = 1.0
af = f"loudnorm=I=-14:TP=-1.5:LRA=11,afade=t=out:st={total - fo:.2f}:d={fo}"
vfin = f"fade=t=out:st={total - 0.35:.2f}:d=0.35:color={fade_end}"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-ss", str(a.music_start), "-t", f"{total:.2f}", "-i", a.song, "-vf", vfin, "-af", af, "-map", "0:v", "-map", "1:a",
                "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(dst)], check=True)
print(dst, f"{total:.1f} с")
