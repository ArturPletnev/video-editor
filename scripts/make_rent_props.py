#!/usr/bin/env python3
"""props для композиции Rent: make_rent_props.py <проект> -> projects/<p>/rent_props.json (подсказки в секундах из shots.json overlays)"""
import json, pathlib, sys
root = pathlib.Path(__file__).resolve().parent.parent
d = root / "projects" / sys.argv[1]
cfg = json.load(open(d / "shots.json")); M = json.load(open(d / "map.json")); ov = cfg["overlays"]
props = {"video": "cut.mp4", "durationSec": M["duration"], "bpm": cfg["bpm"],
         "segments": [{"start": s["start"], "end": s["end"], "zoom": s["zoom"], "transition": s.get("transition")} for s in M["segments"]],
         **{k: ov[k] for k in ("time", "place", "rent")}}
json.dump(props, open(d / "rent_props.json", "w"), ensure_ascii=False, indent=1); print(d / "rent_props.json", props["durationSec"])
