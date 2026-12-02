#!/usr/bin/env python3
"""Закадровая озвучка (мужской голос, Piper TTS, ONNX) и сведение: make_voiceover.py <проект> --voice ruslan|dmitri|denis
Реплики из projects/<p>/voiceover.json привязаны к долям (beat). Вход: stems/music.wav и stems/sfx.wav (make_music_promo.py).
Выход: stems/voiceover_<voice>.wav и mix_vo_<voice>.wav (музыка приглушается под голосом)."""
import argparse, json, pathlib, subprocess, tempfile, wave
import numpy as np
SR = 48000
root = pathlib.Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser(); ap.add_argument("proj"); ap.add_argument("--voice", default="ruslan"); ap.add_argument("--duck", type=float, default=0.85, help="насколько глушить музыку под голосом (0..1)"); ap.add_argument("--vgain", type=float, default=None); ap.add_argument("--recording", action="store_true", help="использовать свою запись (projects/<p>/voice_regions.json) вместо TTS"); ap.add_argument("--target", type=float, default=-16.0, help="целевой RMS фразы, dBFS (для записи)"); ap.add_argument("--peak", type=float, default=-3.0, help="максимальный пик фразы, dBFS"); a = ap.parse_args()
d = root / "projects" / a.proj; cfg = json.load(open(d / "shots.json")); vo = json.load(open(d / "voiceover.json"))
B = 60 / cfg["bpm"]
if a.vgain is None: a.vgain = 1.0 if a.recording else 1.7
model = root / f"assets/voices/ru_RU-{a.voice}-medium.onnx"
tts_py = root / ".venv-tts/bin/python"
FX = "highpass=f=85,equalizer=f=140:t=q:w=1:g=2.5,equalizer=f=3400:t=q:w=1.2:g=3,acompressor=threshold=-22dB:ratio=3.5:attack=4:release=70:makeup=4,aecho=0.8:0.7:55:0.10,alimiter=limit=0.9"

def rd(p):
    with wave.open(str(p)) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
        return x.reshape(-1, w.getnchannels()).mean(1)
def save(p, x, ch=1):
    with wave.open(str(p), "wb") as o:
        o.setnchannels(ch); o.setsampwidth(2); o.setframerate(SR); o.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())

music, sfx = rd(d / "stems/music.wav"), rd(d / "stems/sfx.wav"); N = len(music)
voice = np.zeros(N, np.float32); tmp = pathlib.Path(tempfile.mkdtemp())
if a.recording:
    a.voice = "me"; rg = json.load(open(d / "voice_regions.json")); rec = rd(d / rg["recording"])
for i, ln in enumerate(vo["lines"]):
    if a.recording:
        c0, c1 = rg["cuts"][i]; x = rec[int(c0 * SR):int(c1 * SR)].copy(); window = ln["max_beats"] * B; dur = len(x) / SR
        if dur > window:                                  # лёгкое ускорение, не более x1.25
            tempo = min(1.25, dur / window); raw = tmp / f"r{i}.wav"; fin = tmp / f"f{i}.wav"; save(raw, x)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-af", f"atempo={tempo}", "-ar", str(SR), "-ac", "1", str(fin)], check=True); x = rd(fin)
        else: tempo = 1.0
        fd = int(.015 * SR); x[:fd] *= np.linspace(0, 1, fd); x[-fd:] *= np.linspace(1, 0, fd)
        act = np.abs(x) > np.abs(x).max() * 0.03; cur = 20 * np.log10(np.sqrt((x[act] ** 2).mean()) + 1e-9)
        pk = 20 * np.log10(np.abs(x).max() + 1e-9); gdb = max(-6, min(18, a.target - cur, a.peak - pk)); x *= 10 ** (gdb / 20)   # выравниваем громкость фраз, пик не выше a.peak
        t0 = int(round(ln["beat"] * B * SR)); n = min(len(x), N - t0); voice[t0:t0 + n] += x[:n]
        print(f"  {ln['beat']:5.1f} бит  {dur:4.2f}с{', ускорено x%.2f' % tempo if tempo > 1 else ''}, gain {gdb:+.1f} дБ  «{ln['text']}»"); continue
    raw, fin = tmp / f"r{i}.wav", tmp / f"f{i}.wav"
    subprocess.run([str(tts_py), "-m", "piper", "-m", str(model), "--length-scale", str(vo.get("length_scale", 1.0)), "-f", str(raw)],
                   input=ln["text"].encode(), check=True, capture_output=True)
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(raw)]))
    window = ln["max_beats"] * B; tempo = max(1.0, min(1.25, dur / window)) if dur > window else 1.0
    af = (f"atempo={tempo}," if tempo > 1 else "") + FX
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-af", af, "-ar", str(SR), "-ac", "1", str(fin)], check=True)
    x = rd(fin); t0 = int(round(ln["beat"] * B * SR)); n = min(len(x), N - t0)
    voice[t0:t0 + n] += x[:n]
    print(f"  {ln['beat']:5.1f} бит  {dur:4.2f}с → {len(x)/SR:4.2f}с (окно {window:.2f}с{', ускорено x%.2f' % tempo if tempo > 1 else ''}) «{ln['text']}»")
save(d / f"stems/voiceover_{a.voice}.wav", voice)

# приглушаем музыку под голосом
w = int(.03 * SR); e = np.convolve(np.abs(voice), np.ones(w) / w, "same"); active = (e > 0.015).astype(np.float32)
g = np.empty_like(active); s = 0.0; atk, rel = 1 - np.exp(-1 / (.05 * SR)), 1 - np.exp(-1 / (.30 * SR))
for i, x in enumerate(active): s += (atk if x > s else rel) * (x - s); g[i] = s
music_gain = 1.0 - a.duck * g
mix = voice * a.vgain + music * 0.9 * music_gain + sfx * 0.6
pk = np.abs(mix).max()
if pk > 0.89: mix *= 0.89 / pk                         # линейное масштабирование вместо tanh: без искажений голоса
save(d / f"mix_vo_{a.voice}.wav", np.stack([mix, mix], 1).reshape(-1), 2); act = e > 0.015; rms = lambda x: 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9)
print("mix_vo_%s.wav: голос %.1f dBFS, музыка под голосом %.1f dBFS (разница %.1f дБ)" % (a.voice, rms((voice * a.vgain)[act]), rms((music * 0.9 * music_gain)[act]), rms((voice * a.vgain)[act]) - rms((music * 0.9 * music_gain)[act])))
