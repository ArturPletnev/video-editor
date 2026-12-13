#!/usr/bin/env python3
"""Рилс «комната день/ночь» (3 варианта, без ИИ-вставок): make_room_reel.py <seq|alt|wipe> <песня.m4a> [--music-start СЕК]
Нужны projects/room/{day_blur,night_blur}.mp4 (window_fx.py --blur: окно размыто на оригинале). Результат: output/room_<вариант>.mp4.
seq  — сначала весь день, потом вся ночь (мягкое затемнение на стыке).
alt  — шторка, затем плавное чередование день/ночь по 2 доли (растворение 0.55 с, без вспышек), конец в чёрное.
wipe — день, затем «проявление» ночи мягкой шторкой на том же движении камеры.
Совмещение дня и ночи: ход камеры почти одинаковый, ночное время = дневное − night-off."""
import argparse, pathlib, subprocess
root = pathlib.Path(__file__).resolve().parent.parent; R = root / "projects/room"
ap = argparse.ArgumentParser(); ap.add_argument("variant", choices=["seq", "alt", "wipe"]); ap.add_argument("song"); ap.add_argument("--music-start", type=float, default=22.97)
ap.add_argument("--bpm", type=float, default=95.1); ap.add_argument("--night-off", type=float, default=0.5); a = ap.parse_args()
B = 60 / a.bpm; DAY, NIGHT = R / "day_blur.mp4", R / "night_blur.mp4"; off = {"d": 0.0, "n": a.night_off}
def aligned(bounds, kinds, X, total, name="xfade"):
    """bounds: моменты стыков (с, выходное время), kinds: 'd'/'n' для каждого сегмента (len(bounds)+1)."""
    segs, tr = [], []
    edges = [0.0] + list(bounds) + [total]
    for i, k in enumerate(kinds):
        t0 = 0.0 if i == 0 else edges[i] - X / 2; t1 = total if i == len(kinds) - 1 else edges[i + 1] + X / 2
        segs.append((k, t0 - off[k], t1 - t0)); tr.append(X)
    return segs, tr[:-1]
if a.variant == "seq":
    segs = [("d", 0.0, 24 * B), ("n", 0.0, 20 * B)]; trs = [0.9]; kind = "fadeblack"
elif a.variant == "alt":
    X = 0.55; bounds = [B * n for n in (3, 5, 7, 9, 11, 13, 15, 17, 19)]; segs, trs = aligned(bounds, "dndndndndn", X, 21 * B); kind = "fade"
else:
    X = 2.5; segs, trs = aligned([B * 8], "dn", X, 20 * B); kind = "smoothleft"
parts, labels = [], []
for i, (k, ss, dur) in enumerate(segs):
    parts.append(f"[{0 if k == 'd' else 1}:v]trim=start={ss:.3f}:duration={dur:.3f},setpts=PTS-STARTPTS,fps=30[s{i}]")
cur, length = "s0", segs[0][2]
for i in range(1, len(segs)):
    X = trs[i - 1]; parts.append(f"[{cur}][s{i}]xfade=transition={kind}:duration={X:.3f}:offset={length - X:.3f}[x{i}]"); cur = f"x{i}"; length += segs[i][2] - X
total = length; fo = 0.5
parts.append(f"[{cur}]fade=t=out:st={total - fo:.2f}:d={fo},format=yuv420p[o]")
dst = root / f"output/room_{a.variant}.mp4"; dst.parent.mkdir(exist_ok=True)
af = f"loudnorm=I=-14:TP=-1.5:LRA=11,afade=t=out:st={total - 1.0:.2f}:d=1.0"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(DAY), "-i", str(NIGHT), "-ss", str(a.music_start), "-t", f"{total:.2f}", "-i", a.song, "-filter_complex", ";".join(parts), "-af", af,
                "-map", "[o]", "-map", "2:a", "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(dst)], check=True)
print(dst, f"{total:.1f} с")
