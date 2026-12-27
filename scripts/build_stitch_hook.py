#!/usr/bin/env python3
"""Стич: подпись-хук «из-за спины». Текст выезжает из-за человека (он закрывает буквы) и встаёт вверху.
usage: build_stitch_hook.py <src.mp4> <Rubik.ttf> <out.mp4> [--stills t1,t2,...]
Силуэт: DeepLab (человек) + тёмное кресло по яркости. Маска считается только пока идёт выезд."""
import argparse, subprocess, sys
import cv2, numpy as np, torch
from PIL import Image, ImageDraw, ImageFont
from torchvision.models.segmentation import deeplabv3_resnet50, DeepLabV3_ResNet50_Weights

ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("font"); ap.add_argument("out"); ap.add_argument("--stills")
a = ap.parse_args()
W, H = 1080, 1920
LINES = [("ПОКАЗАЛОСЬ", (255, 255, 255)), ("ИЛИ", (255, 255, 255)), ("НЕТ?", (47, 216, 245))]
OUTLINE = (11, 27, 58)
CX, CY_END, CY_START = 440, 430, 1150          # центр блока (правые 230 px свободны), конец и старт выезда
T_PRE, T_IN, T_HOLD_END = 0.3, 0.8, 6.0                      # выезд 0,7 с, текст держится до 6,0 с и убирается резко

def make_text():
    f = ImageFont.truetype(a.font, 150); f.set_variation_by_name("Black")
    lay = Image.new("RGBA", (1500, 520), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); y = 10
    for i, (t, col) in enumerate(LINES):
        fs = f if t != "ИЛИ" else ImageFont.truetype(a.font, 105)
        if t == "ИЛИ": fs.set_variation_by_name("Black")
        w = d.textlength(t, font=fs); d.text(((1500 - w) / 2, y), t, font=fs, fill=col + (255,), stroke_width=11, stroke_fill=OUTLINE + (255,))
        y += 175 if t != "ПОКАЗАЛОСЬ" else 165
    return lay.crop(lay.getbbox())
TXT = make_text()
tw = 780 / TXT.width; TXT = TXT.resize((int(TXT.width * tw), int(TXT.height * tw)), Image.LANCZOS)

w_ = DeepLabV3_ResNet50_Weights.DEFAULT; seg = deeplabv3_resnet50(weights=w_).eval(); cats = w_.meta["categories"]
def silhouette(rgb):
    with torch.no_grad(): o = seg(w_.transforms()(Image.fromarray(rgb)).unsqueeze(0))["out"][0].argmax(0).numpy()
    m = (o == cats.index("person")).astype("uint8") * 255
    m = cv2.resize(m, (W, H), interpolation=cv2.INTER_NEAREST)
    m[:, :int(W * 0.05)] = 0; m[:int(H * 0.45)] = 0            # отражение в зеркале и всё выше человека не считаем
    g = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY); dark = ((g < 55) * 255).astype("uint8")
    reg = np.zeros_like(dark); reg[int(H * .53):, 230:760] = 255; dark &= reg           # кресло: тёмное в зоне вокруг человека
    m = cv2.bitwise_or(m, dark); k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, k); return cv2.GaussianBlur(m, (7, 7), 0) / 255.0

def ease(x): return 1 - (1 - min(1, max(0, x))) ** 3
def comp(rgb, t, mask):
    if t >= T_HOLD_END: return rgb
    p = ease((t - T_PRE) / T_IN); s = 1.0; cy = CY_START + (CY_END - CY_START) * p
    im = TXT.resize((max(1, int(TXT.width * s)), max(1, int(TXT.height * s))), Image.LANCZOS)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); lay.alpha_composite(im, (int(CX - im.width / 2), int(cy - im.height / 2)))
    base = Image.fromarray(rgb).convert("RGBA"); base.alpha_composite(lay); out = np.array(base.convert("RGB")).astype(float)
    if mask is not None and t < T_PRE + T_IN + 0.05:
        out = out * (1 - mask[..., None]) + rgb.astype(float) * mask[..., None]
    return out.astype("uint8")

cap = cv2.VideoCapture(a.src); fps = cap.get(cv2.CAP_PROP_FPS)
stills = [float(x) for x in a.stills.split(",")] if a.stills else None
if stills:
    for t in stills:
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(t * fps)); ok, fr = cap.read(); rgb = cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)
        res = comp(rgb, t, silhouette(rgb) if t < T_PRE + T_IN + .05 else None)
        cv2.imwrite(f"{a.out}_{t:.2f}.jpg", cv2.cvtColor(res, cv2.COLOR_RGB2BGR)); print("still", t)
    sys.exit()
pr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-i", a.src,
    "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "copy", "-shortest", a.out], stdin=subprocess.PIPE)
i = 0
while True:
    ok, fr = cap.read()
    if not ok: break
    t = i / fps; rgb = cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)
    pr.stdin.write(comp(rgb, t, silhouette(rgb) if t < T_PRE + T_IN + .05 else None).tobytes()); i += 1
pr.stdin.close(); pr.wait(); print("ГОТОВО", i, "кадров")
