#!/usr/bin/env python3
"""props для композиции Ad: make_ad_props.py <проект> -> projects/<p>/ad_props.json
Читает projects/<p>/{words.json, map.json (после edl_cut.py), cards.json (окна, время в исходнике)} и presets/ad.json."""
import json, pathlib, sys
root = pathlib.Path(__file__).resolve().parent.parent
d = root / "projects" / sys.argv[1]
M = json.load(open(d / "map.json")); C = json.load(open(d / "cards.json")); P = json.load(open(root / "presets/ad.json"))
def to_out(t, side):
    S = M["segments"]
    for g in S:
        if g["s"] - 1e-6 <= t <= g["e"] + 1e-6: return g["out_start"] + (t - g["s"]) / g["rate"]
    if side == "start":
        nxt = [g for g in S if g["s"] > t]; return nxt[0]["out_start"] if nxt else S[-1]["out_end"]
    prv = [g for g in S if g["e"] < t]; return prv[-1]["out_end"] if prv else 0.0
r3 = lambda x: round(x, 3)
words = [dict(w, start=r3(to_out(w["start"], "start")), end=r3(to_out(w["end"], "end"))) for w in json.load(open(d / "words.json"))["words"] if M["segments"][0]["s"] - 1 <= w["start"] <= M["segments"][-1]["e"] + 0.2]
cards = [{**c, "start": r3(to_out(c["start"], "start")), "end": r3(to_out(c["end"], "end"))} for c in C["cards"]]
dur = M["duration"]; ph, so = C["phone"], C["social"]
props = {"video": "ad_base.mp4", "durationSec": r3(dur), "intro": C["intro"], "outro": C["outro"], "words": words, "cards": cards,
         "phone": {"start": r3(to_out(ph["start"], "start")), "end": r3(dur), "text": ph["text"], "shrinkAt": r3(to_out(ph["shrinkAt"], "start"))},
         "social": {"start": r3(to_out(so["start"], "start")), "end": r3(dur)}, "preset": P["captions"]}
json.dump(props, open(d / "ad_props.json", "w"), ensure_ascii=False, indent=1); print(d / "ad_props.json", r3(dur), "карточек", len(cards))
