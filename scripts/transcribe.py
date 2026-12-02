#!/usr/bin/env python3
"""Транскрипт с таймкодами слов -> JSON (для субтитров по словам).
usage: transcribe.py видео.mp4 [--model small] [--lang ru] > words.json"""
import argparse, json, sys
from faster_whisper import WhisperModel
p = argparse.ArgumentParser()
p.add_argument("video"); p.add_argument("--model", default="small"); p.add_argument("--lang", default="ru")
a = p.parse_args()
m = WhisperModel(a.model, device="cpu", compute_type="int8")
segs, _ = m.transcribe(a.video, language=a.lang, word_timestamps=True, vad_filter=True)
words = [{"text": w.word.strip(), "start": round(w.start, 2), "end": round(w.end, 2)}
         for s in segs for w in (s.words or [])]
json.dump({"words": words}, sys.stdout, ensure_ascii=False, indent=1)
