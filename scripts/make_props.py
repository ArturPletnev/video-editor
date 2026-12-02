#!/usr/bin/env python3
"""Собирает props для Remotion: make_props.py <проект> <видео в templates/public> <пресет.json>
Читает projects/<p>/{words.json, annotations.json, map.json}. Если есть map.json (после edl_cut.py),
времена слов и аннотаций пересчитываются из исходной таймлинии в выходную. Пишет projects/<p>/props.json."""
import json, pathlib, subprocess, sys
root = pathlib.Path(__file__).resolve().parent.parent
proj, video, preset = sys.argv[1], sys.argv[2], sys.argv[3]
d = root / "projects" / proj
M = json.load(open(d / "map.json")) if (d / "map.json").exists() else None

def to_out(t, side):
    """side='start' — для начала интервала, 'end' — для конца; точки в вырезанных паузах прижимаются к границе."""
    if not M: return t
    S = M["segments"]
    for g in S:
        if g["s"] - 1e-6 <= t <= g["e"] + 1e-6: return g["out_start"] + (t - g["s"]) / g["rate"]
    if side == "start":
        nxt = [g for g in S if g["s"] > t]
        return nxt[0]["out_start"] if nxt else S[-1]["out_end"]
    prv = [g for g in S if g["e"] < t]
    return prv[-1]["out_end"] if prv else 0.0

words = [dict(w, start=round(to_out(w["start"], "start"), 3), end=round(to_out(w["end"], "end"), 3))
         for w in json.load(open(d / "words.json"))["words"]]
ann = json.load(open(d / "annotations.json")) if (d / "annotations.json").exists() else []
for a in ann:
    a["start"], a["end"] = round(to_out(a["start"], "start"), 3), round(to_out(a["end"], "end"), 3)
    kf, seen = [], set()
    for k in a["target"]:
        t = round(to_out(k["t"], "start"), 3)
        if t not in seen: seen.add(t); kf.append({**k, "t": t})
    a["target"] = sorted(kf, key=lambda k: k["t"])

if M:
    dur = M["duration"]
    segs = [{"start": g["out_start"], "end": g["out_end"], "zoom": g.get("zoom", [1, 1]), "transition": g.get("transition"), "sfx": g.get("sfx")} for g in M["segments"]]
    ov = M.get("overlays", {})
else:
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(root / "templates/public" / video)]))
    segs, ov = [], {}
if "plate" in ov: ov["plate"]["start"] = round(dur - ov["plate"]["dur"], 3)
props = {"video": video, "durationSec": round(dur, 3), "words": words, "annotations": ann, "segments": segs,
         "overlays": ov, "preset": json.load(open(root / preset))}
json.dump(props, open(d / "props.json", "w"), ensure_ascii=False, indent=1)
print(d / "props.json", round(dur, 2))
