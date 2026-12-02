#!/usr/bin/env python3
"""Транскрипт с таймкодами слов -> JSON (для субтитров по словам).
usage: transcribe.py видео.mp4 [--model small] [--lang ru] > words.json"""
import argparse, json, subprocess, sys
import numpy as np
from faster_whisper import WhisperModel
p = argparse.ArgumentParser()
p.add_argument("video"); p.add_argument("--model", default="small"); p.add_argument("--lang", default="ru")
a = p.parse_args()
m = WhisperModel(a.model, device="cpu", compute_type="int8")
# Аудио декодируем через ffmpeg: faster-whisper/av иногда конфликтуют по версиям
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", a.video, "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                     check=True, capture_output=True).stdout
audio = np.frombuffer(raw, dtype=np.float32)
segs, _ = m.transcribe(audio, language=a.lang, word_timestamps=True, vad_filter=True)
words = [{"text": w.word.strip(), "start": round(w.start, 2), "end": round(w.end, 2)}
         for s in segs for w in (s.words or [])]
json.dump({"words": words}, sys.stdout, ensure_ascii=False, indent=1)
