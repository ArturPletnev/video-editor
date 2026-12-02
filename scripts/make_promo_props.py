#!/usr/bin/env python3
"""props для композиции Promo: make_promo_props.py <проект> -> projects/<p>/promo_props.json"""
import json, pathlib, sys
root = pathlib.Path(__file__).resolve().parent.parent
d = root / "projects" / sys.argv[1]
cfg = json.load(open(d / "shots.json")); M = json.load(open(d / "map.json")); B = 60 / cfg["bpm"]
sec = lambda beat: round(beat * B, 4)
ov = cfg["overlays"]
iv = lambda o: {"start": sec(o["beat"]), "end": sec(o["beat"] + o["n"])}
props = {
  "video": "cut.mp4", "durationSec": M["duration"], "bpm": cfg["bpm"],
  "segments": [{"start": s["start"], "end": s["end"], "zoom": s["zoom"], "transition": s.get("transition"), "solid": s["src"] == "solid"} for s in M["segments"]],
  "logo": iv(ov["logo"]), "end": {**iv(ov["end"]), "url": ov["end"]["url"], "line": ov["end"]["line"]},
  "kinetic": [{"text": k["text"], **iv(k)} for k in ov["kinetic"]],
  "tv": {**iv(ov["tv"]), "text": ov["tv"]["text"]},
}
json.dump(props, open(d / "promo_props.json", "w"), ensure_ascii=False, indent=1); print(d / "promo_props.json", props["durationSec"])
