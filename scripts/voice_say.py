#!/usr/bin/env python3
"""Озвучка голосом Артура (Qwen3-TTS, клонирование по опорной записи). Запуск в GitHub Actions.
  voice_say.py --ref ref.wav --text-file say.txt --lang ru --out out.wav
Каждая непустая строка текста — отдельная фраза, между ними пауза 0,25 с.
Расшифровку опорной записи делаем Whisper'ом (нужна модели). Текст в лог не печатаем."""
import argparse, subprocess, numpy as np, soundfile as sf, torch
from faster_whisper import WhisperModel
from qwen_tts import Qwen3TTSModel

LANGS = {"ru": "Russian", "en": "English", "de": "German", "fr": "French", "es": "Spanish",
         "it": "Italian", "pt": "Portuguese", "ja": "Japanese", "ko": "Korean", "zh": "Chinese"}
ap = argparse.ArgumentParser()
ap.add_argument("--ref", required=True); ap.add_argument("--text-file", required=True)
ap.add_argument("--lang", default="ru"); ap.add_argument("--out", required=True); ap.add_argument("--sync", help="rsync-папка для каждой фразы")
a = ap.parse_args()
segs, _ = WhisperModel("small", device="cpu", compute_type="int8").transcribe(a.ref, language="ru", vad_filter=True)
ref_text = " ".join(s.text.strip() for s in segs)
m = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-Base", device_map="cpu", dtype=torch.float32)
prompt = m.create_voice_clone_prompt(ref_audio=a.ref, ref_text=ref_text, x_vector_only_mode=False)
lines = [l.strip() for l in open(a.text_file, encoding="utf-8") if l.strip()]
parts, sr = [], None
stem = a.out.rsplit(".", 1)[0]
for i, line in enumerate(lines, 1):
    w, sr = m.generate_voice_clone(text=line, language=LANGS[a.lang], voice_clone_prompt=prompt,
                                   max_new_tokens=max(80, len(line) * 3))   # без предела короткая фраза может «уйти» и съесть память
    sf.write(f"{stem}_{i:02d}.wav", w[0], sr)
    if a.sync: subprocess.run(["rsync", "-a", f"{stem}_{i:02d}.wav", a.sync], check=False)
    parts += [w[0], np.zeros(int(sr * .25), dtype=w[0].dtype)]
    print(f"фраза {i}/{len(lines)} готова", flush=True)
sf.write(a.out, np.concatenate(parts[:-1]), sr)
