#!/usr/bin/env python3
"""Улучшение ролика со Стичем: enhance_stitch.py in.mp4 out.mp4 [--preview t1 t2 ...]
Видео: Стич (сине-фиолетовая маска в зоне картины) подгоняется под тёплый свет комнаты (мягче насыщенность и яркость, тёплый тон), мягкая тень на стене;
весь кадр: лёгкий hqdn3d, подъём теней, чуть резкости. Звук: loudnorm 2 прохода до −14 LUFS, пик −1,5 дБ."""
import subprocess, sys, json, re, numpy as np, cv2
src, dst = sys.argv[1], sys.argv[2]; prev = [float(x) for x in sys.argv[4:]] if len(sys.argv) > 3 and sys.argv[3] == "--preview" else None
W, H = 1080, 1920; X0, X1, Y0, Y1 = 0, 640, 600, 1500
def stitch_grade(f):
    c = f[Y0:Y1, X0:X1]; hsv = cv2.cvtColor(c, cv2.COLOR_BGR2HSV)
    m = ((hsv[..., 0] >= 108) & (hsv[..., 0] <= 150) & (hsv[..., 1] > 55) & (hsv[..., 2] > 35)).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)); k, lab, st, _ = cv2.connectedComponentsWithStats(m); keep = np.zeros_like(m)
    for j in range(1, k):
        if st[j, cv2.CC_STAT_AREA] >= 4000: keep[lab == j] = 1
    if keep.sum() == 0: return f
    keep = cv2.morphologyEx(keep, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (61, 61)))  # глаза, рот, зубы внутрь маски
    cnt, _ = cv2.findContours(keep, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE); fill = np.zeros_like(keep); cv2.drawContours(fill, cnt, -1, 1, -1)
    al = cv2.GaussianBlur(fill.astype(np.float32), (0, 0), 3)[..., None]
    sh = cv2.warpAffine(fill.astype(np.float32), np.float32([[1, 0, 20], [0, 1, 34]]), (c.shape[1], c.shape[0])); sh = cv2.GaussianBlur(sh, (0, 0), 16)[..., None]
    cf = c.astype(np.float32)
    g = cv2.cvtColor(c, cv2.COLOR_BGR2GRAY).astype(np.float32)[..., None]
    st_ = g + (cf - g) * 0.88                                          # насыщенность мягче
    st_ = st_ * np.float32([0.93, 0.95, 0.99])                          # чуть темнее и теплее (B,G,R)
    out = cf * (1 - al) + st_ * al
    out = out * (1 - np.clip(sh - al, 0, 1) * 0.32)                      # тень на стене
    f = f.copy(); f[Y0:Y1, X0:X1] = np.clip(out, 0, 255).astype(np.uint8); return f
def frames():
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE); n = W * H * 3
    while (b := p.stdout.read(n)) and len(b) == n: yield np.frombuffer(b, np.uint8).reshape(H, W, 3)
if prev:
    allf = {}; fps = 30
    for i, f in enumerate(frames()):
        t = i / fps
        for q in prev:
            if abs(t - q) < 1 / fps / 2 + 1e-6: allf[q] = f.copy()
    for q, f in allf.items():
        cv2.imwrite(f"projects/st4/pv_{q}.jpg", cv2.resize(np.hstack([f[Y0 - 100:Y1 - 100, 0:W // 2 + 100], stitch_grade(f)[Y0 - 100:Y1 - 100, 0:W // 2 + 100]]), None, fx=.6, fy=.6))
    sys.exit()
# громкость: 1-й проход
m = subprocess.run(["ffmpeg", "-hide_banner", "-i", src, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-vn", "-f", "null", "-"], capture_output=True, text=True).stderr
j = json.loads(m[m.rindex("{"):m.rindex("}") + 1])
af = f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true"
vf = "hqdn3d=1.5:1.5:4:4,eq=gamma=1.07:contrast=1.03:saturation=1.03,unsharp=5:5:0.5:5:5:0.0"
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", "30", "-i", "-", "-i", src, "-map", "0:v", "-map", "1:a",
    "-vf", vf, "-af", af, "-c:v", "libx264", "-crf", "14", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", dst], stdin=subprocess.PIPE)
for i, f in enumerate(frames()):
    enc.stdin.write(stitch_grade(f).tobytes())
enc.stdin.close(); enc.wait(); print("ГОТОВО")
