#!/usr/bin/env python3
"""Собирает props для Remotion: make_props.py <проект> <видео в templates/public> <пресет.json>
Ожидает projects/<проект>/{words.json,annotations.json}; пишет projects/<проект>/props.json"""
import json, subprocess, sys, pathlib
proj, video, preset = sys.argv[1], sys.argv[2], sys.argv[3]
root = pathlib.Path(__file__).resolve().parent.parent
d = root / "projects" / proj
dur = float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0", str(root/"templates/public"/video)]))
p = json.load(open(root / preset))
ann = json.load(open(d/"annotations.json")) if (d/"annotations.json").exists() else []
props = {"video": video, "durationSec": round(dur, 3), "words": json.load(open(d/"words.json"))["words"], "annotations": ann, "preset": p}
json.dump(props, open(d/"props.json","w"), ensure_ascii=False, indent=1)
print(d/"props.json", dur)
