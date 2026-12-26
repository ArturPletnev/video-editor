#!/usr/bin/env python3
"""Проба клонирования голоса. Запуск (в GitHub Actions, CPU):
  voice_bench.py --model chatterbox|qwen|espeech|xtts --refs <папка с записями> --out <папка>
Для каждой записи вырезает опорный фрагмент (8–15 с) с расшифровкой, синтезирует тексты
на русском и английском, считает ошибку распознавания (WER) по Whisper и пишет results.json.
Тексты записей в лог не печатаем (репозиторий публичный)."""
import argparse, glob, json, os, re, subprocess, sys, time
import soundfile as sf

TEXTS = {
    "ru1": ("ru", "Всем привет! Сегодня расскажу, как приготовить коктейль, который понравится всем гостям."),
    "ru2": ("ru", "Этот напиток получается мягким и свежим. Попробуйте повторить дома, и вы удивитесь, как это просто."),
    "en1": ("en", "Hello everyone! Today I will show you how to make a cocktail that every guest will love."),
}
LANG_NAME = {"ru": "Russian", "en": "English"}
_whisper = None

def whisper():
    global _whisper
    if _whisper is None:
        from faster_whisper import WhisperModel
        _whisper = WhisperModel("small", device="cpu", compute_type="int8")
    return _whisper

def prep_ref(src, dst_dir):
    """Конвертирует запись в wav 24 кГц и режет первый связный фрагмент 8–15 с с расшифровкой."""
    base = os.path.splitext(os.path.basename(src))[0]
    wav = os.path.join(dst_dir, base + ".wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-ac", "1", "-ar", "24000", wav], check=True)
    segs, _ = whisper().transcribe(wav, language="ru", vad_filter=True)
    segs = list(segs)
    start = end = None; text = []
    for s in segs:
        if start is None: start = s.start
        if text and s.start - end > 1.0 and end - start >= 8: break
        text.append(s.text.strip()); end = s.end
        if end - start >= 15: break
    if start is None:
        return None
    data, sr = sf.read(wav)
    clip = os.path.join(dst_dir, base + "_ref.wav")
    sf.write(clip, data[int(max(0, start - .1) * sr):int((end + .1) * sr)], sr)
    return clip, " ".join(text), end - start

def norm(t):
    t = t.lower().replace("ё", "е").replace("+", "")
    return re.sub(r"[^\w\s]", " ", t).split()

def wer(ref, hyp):
    r, h = norm(ref), norm(hyp)
    d = list(range(len(h) + 1))
    for i, rw in enumerate(r, 1):
        p, d[0] = d[0], i
        for j, hw in enumerate(h, 1):
            p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (rw != hw))
    return d[len(h)] / max(1, len(r))

def make_engine(name):
    import torch
    if name == "chatterbox":
        from chatterbox.mtl_tts import ChatterboxMultilingualTTS
        m = ChatterboxMultilingualTTS.from_pretrained(device="cpu", t3_model="v3")
        def run(text, lang, ref, ref_text, out):
            w = m.generate(text, language_id=lang, audio_prompt_path=ref)
            sf.write(out, w.squeeze().cpu().numpy(), m.sr)
        return run, {"ru", "en"}
    if name == "qwen":
        from qwen_tts import Qwen3TTSModel
        m = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-Base", device_map="cpu", dtype=torch.float32)
        cache = {}
        def run(text, lang, ref, ref_text, out):
            if ref not in cache:
                cache[ref] = m.create_voice_clone_prompt(ref_audio=ref, ref_text=ref_text, x_vector_only_mode=False)
            w, sr = m.generate_voice_clone(text=text, language=LANG_NAME[lang], voice_clone_prompt=cache[ref])
            sf.write(out, w[0], sr)
        return run, {"ru", "en"}
    if name == "xtts":
        from TTS.api import TTS
        m = TTS("tts_models/multilingual/multi-dataset/xtts_v2")
        def run(text, lang, ref, ref_text, out):
            m.tts_to_file(text=text, speaker_wav=ref, language=lang, file_path=out)
        return run, {"ru", "en"}
    if name == "espeech":
        from huggingface_hub import hf_hub_download
        from ruaccent import RUAccent
        from f5_tts.infer.utils_infer import infer_process, load_model, load_vocoder, preprocess_ref_audio_text
        from f5_tts.model import DiT
        repo = "ESpeech/ESpeech-TTS-1_SFT-256K"
        model = load_model(DiT, dict(dim=1024, depth=22, heads=16, ff_mult=2, text_dim=512, conv_layers=4),
                           hf_hub_download(repo, "espeech_tts_256k.pt"), vocab_file=hf_hub_download(repo, "vocab.txt"))
        vocoder = load_vocoder()
        acc = RUAccent(); acc.load(omograph_model_size="turbo3.1", use_dictionary=True, tiny_mode=False)
        def run(text, lang, ref, ref_text, out):
            rp, rt = preprocess_ref_audio_text(ref, acc.process_all(ref_text))
            w, sr, _ = infer_process(rp, rt, acc.process_all(text), model, vocoder,
                                     cross_fade_duration=0.15, nfe_step=32, speed=1.0)
            sf.write(out, w, sr)
        return run, {"ru"}
    sys.exit("неизвестная модель " + name)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True); ap.add_argument("--refs", required=True); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    refs = []
    for f in sorted(glob.glob(os.path.join(a.refs, "*"))):
        r = prep_ref(f, a.out)
        if r: refs.append((os.path.splitext(os.path.basename(f))[0].replace(" ", "_"),) + r)
    print("опорных фрагментов:", len(refs), [round(r[3], 1) for r in refs], flush=True)
    run, langs = make_engine(a.model)
    res = []
    for rid, clip, rtext, rdur in refs:
        for tid, (lang, text) in TEXTS.items():
            if lang not in langs: continue
            out = os.path.join(a.out, f"{a.model}_{rid}_{tid}.wav")
            t0 = time.time()
            try:
                run(text, lang, clip, rtext, out)
                dur = sf.info(out).duration
                segs, _ = whisper().transcribe(out, language=lang)
                w = wer(text, " ".join(s.text for s in segs))
                res.append(dict(ref=rid, text=tid, lang=lang, seconds=round(time.time() - t0, 1), audio_s=round(dur, 1), wer=round(w, 2)))
            except Exception as e:
                res.append(dict(ref=rid, text=tid, lang=lang, error=f"{type(e).__name__}: {str(e)[:200]}"))
            print(res[-1], flush=True)
    json.dump(res, open(os.path.join(a.out, "results.json"), "w"), ensure_ascii=False, indent=1)

main()
