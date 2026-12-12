#!/usr/bin/env python3
"""props для композиции Trip: make_trip_props.py <проект> -> projects/<p>/trip_props.json"""
import json, pathlib, sys
root = pathlib.Path(__file__).resolve().parent.parent
d = root / "projects" / sys.argv[1]; cfg = json.load(open(d / "shots.json")); B = 60 / cfg["bpm"]; FPS = cfg.get("fps", 30)
fr = lambda beat: round(beat * B * FPS) / FPS
iv = lambda o: {"start": fr(o["beat"]), "end": fr(o["beat"] + o["n"])}
shots = [{"clip": f"{i:02d}.mp4", **iv(s), "tr": s.get("tr", "flash"), "big": bool(s.get("big"))} for i, s in enumerate(cfg["shots"])]
props = {"durationSec": fr(cfg["end"]["beat"] + cfg["end"]["n"]), "bpm": cfg["bpm"], "phone": cfg["end"]["phone"], "logo": iv(cfg["logo"]), "end": iv(cfg["end"]),
         "shots": shots, "words": [{**iv(w), "text": w["text"]} for w in cfg["words"]]}
json.dump(props, open(d / "trip_props.json", "w"), ensure_ascii=False, indent=1); print(d / "trip_props.json", props["durationSec"])
