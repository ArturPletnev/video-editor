#!/usr/bin/env python3
"""Рилс «комната день/ночь» без размытия: make_room_reel.py <A|B> <песня.m4a> [--music-start СЕК] -> output/room_<A|B>.mp4
Нужны projects/room/{day_full,night_full}.mp4 (window_fx.py: ИИ-окно в диапазоне, дымка/темнота сверху на дворовом ракурсе).
Ход камеры днём и ночью почти одинаков: ночное время = дневное - night-off. Чистое окно есть на ходе камеры p=3.0..6.5 с, поэтому он замедляется (speed<1, интерполяция кадров)
и на нём делаются переходы день<->ночь (xfade). A: шторки (smoothleft/right), стык во двор вверх. B: радиальные (circleopen/close) и вертикальные. C: БЕЗ ИИ (day_noai/night_noai: дымка в окне днём, затемнение ночью): длинный ход камеры 1.3..9 с, 2 смены в нём + стык во двор."""
import argparse, pathlib, subprocess
root = pathlib.Path(__file__).resolve().parent.parent; R = root / "projects/room"
ap = argparse.ArgumentParser(); ap.add_argument("variant", choices=["A", "B", "C", "D", "C2", "D2", "ALT", "D3"]); ap.add_argument("song"); ap.add_argument("--music-start", type=float, default=22.97)
ap.add_argument("--night-off", type=float, default=0.5); ap.add_argument("--speed", type=float, default=0.45); a = ap.parse_args()
OFF = {"d": 0.0, "n": a.night_off}
def S(k, ss, dur, r=1.0, crop=None): return dict(k=k, ss=ss, dur=dur, r=r, crop=crop, out=dur / r)
def pan(P0, P1, r, kinds, X, bounds=None):
    """сегменты на общем ходе камеры p=P0..P1 с перекрытием X (в выходном времени), чередование по kinds"""
    total = (P1 - P0) / r; n = len(kinds); bounds = bounds or [total * i / n for i in range(1, n)]; segs = []
    for i, k in enumerate(kinds):
        t0 = 0.0 if i == 0 else bounds[i - 1] - X / 2; t1 = total if i == n - 1 else bounds[i] + X / 2
        segs.append(S(k, P0 + r * t0 - OFF[k], r * (t1 - t0), r))
    return segs
if a.variant == "D3":      # вид из окна по маске нейросети; только широкие кадры (p=1.5..5.7), замедление 0.4, день->ночь->день по таймлапсу
    OFF["n"] = 0.0; X = 1.0; segs = pan(0.0, 4.2, 0.4, "dnd", X, [1.75, 5.25]); trs = [("fade", X)] * 2
elif a.variant == "ALT":     # понравившийся «alt»: шторка и плавное чередование день/ночь по 2 доли, окно НЕ обрабатывается (оригинальные клипы)
    B = 60 / 95.1; X = 0.55; segs = pan(0.0, 21 * B, 1.0, "dndndndndn", X, [B * k for k in (3, 5, 7, 9, 11, 13, 15, 17, 19)]); trs = [("fade", X)] * 9
elif a.variant == "C2":      # без ИИ, без блюра, без замедления; дворовые кадры кадрированы (дом сверху обрезан)
    YC = (1.4, 0.5, 1.0); segs = [S("d", 0, 1.3)] + pan(1.3, 9.0, 1.0, "dndnd", 0.9) + [S("d", 10.6, 4.0, 1.0, YC), S("n", 9.9, 2.7, 1.0, YC)]
    trs = [("fade", .3), ("smoothleft", 0.9), ("smoothright", 0.9), ("smoothleft", 0.9), ("smoothright", 0.9), ("fade", .5), ("smoothup", 1.0)]
elif a.variant == "D2":    # вид из окна, естественная скорость
    segs = [S("d", 0, 1.3)] + pan(1.3, 10.5, 1.0, "dndnd", 1.0, [1.33, 2.94, 6.9, 8.5]); trs = [("fade", .3)] + [("fade", 1.0)] * 4
elif a.variant == "D":
    X = 1.2; segs = [S("d", 0, 1.3)] + pan(1.3, 10.5, 0.5, "dndn", X, [3.0, 6.6, 15.5])
    trs = [("fade", .3)] + [("fade", X)] * 3
elif a.variant == "C":
    X = 1.1
    segs = [S("d", 0, 1.3)] + pan(1.3, 9.0, 0.6, "dnd", X) + [S("d", 10.6, 3.8, 0.8), S("n", 9.9, 2.6, 0.8)]
    trs = [("fade", .3), ("smoothleft", X), ("smoothright", X), ("fade", .5), ("smoothup", 1.2)]
elif a.variant == "A":
    CL = (1.35, 0.2, 0.95); X = 1.0
    segs = [S("d", 0, 1.3)] + pan(3.0, 6.5, a.speed, "dnd", X) + [S("d", 7.0, 2.2, 0.8, CL), S("d", 10.6, 3.8, 0.8), S("n", 9.9, 2.6, 0.8)]
    trs = [("fade", .5), ("smoothleft", X), ("smoothright", X), ("fade", .5), ("fade", .5), ("smoothup", 1.2)]
else:
    X = 1.0
    segs = [S("d", 0, 1.3)] + pan(3.0, 6.5, a.speed, "dndn", X) + [S("n", 6.0, 2.2, 0.8), S("d", 10.6, 3.8, 0.8)]
    trs = [("fade", .5), ("circleopen", X), ("smoothdown", X), ("circleclose", X), ("fade", .5), ("fade", 1.0)]
parts = []
for i, s in enumerate(segs):
    f = f"[{0 if s['k'] == 'd' else 1}:v]trim=start={s['ss']:.3f}:duration={s['dur']:.3f},setpts=PTS-STARTPTS"
    if s["r"] != 1.0: f += f",setpts=PTS/{s['r']},minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1:search_param=48"
    else: f += ",fps=30"
    if s["crop"]: z, fx, fy = s["crop"]; f += f",crop=iw/{z}:ih/{z}:(iw-iw/{z})*{fx}:(ih-ih/{z})*{fy},scale=1080:1920:flags=lanczos"
    parts.append(f + f",format=yuv420p[s{i}]")
cur, length = "s0", segs[0]["out"]
for i in range(1, len(segs)):
    kind, X_ = trs[i - 1]; parts.append(f"[{cur}][s{i}]xfade=transition={kind}:duration={X_:.3f}:offset={length - X_:.3f}[x{i}]"); cur = f"x{i}"; length += segs[i]["out"] - X_
total = length; parts.append(f"[{cur}]fade=t=out:st={total - 0.5:.2f}:d=0.5,format=yuv420p[o]")
dst = root / f"output/room_{a.variant}.mp4"; dst.parent.mkdir(exist_ok=True)
af = f"loudnorm=I=-14:TP=-1.5:LRA=11,afade=t=out:st={total - 1.0:.2f}:d=1.0"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(R / {"D3": "day_p5.mp4", "ALT": "day.mp4", "C": "day_noai.mp4", "C2": "day_noai2.mp4", "D": "day_plate.mp4", "D2": "day_plate2.mp4"}.get(a.variant, "day_full.mp4")), "-i", str(R / {"D3": "night_p5.mp4", "ALT": "night.mp4", "C": "night_noai.mp4", "C2": "night_noai2.mp4", "D": "night_plate.mp4", "D2": "night_plate2.mp4"}.get(a.variant, "night_full.mp4")), "-ss", str(a.music_start), "-t", f"{total:.2f}", "-i", a.song,
                "-filter_complex", ";".join(parts), "-af", af, "-map", "[o]", "-map", "2:a", "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(dst)], check=True)
print(dst, f"{total:.1f} с")
