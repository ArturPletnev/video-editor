#!/usr/bin/env python3
"""Подставить снятый/сгенерированный вид (горизонтальный таймлапс) в окно комнаты по маске стекла.
usage: window_plate.py <комната 1080x1920.mp4> <вид.mp4> <выход.mp4> --mode day|night [--ss СЕК --t СЕК --plate-ss СЕК --still кадр.png]
Маска стекла по яркости (день) или синеватости (ночь) с заливкой дыр; крупные тёмные предметы (кот, ёлка, шторка) остаются, тонкие ветки заменяются видом.
Вид крепится к окну: положение и масштаб берутся из рамки маски, сглажены по времени."""
import argparse, subprocess
import cv2, numpy as np
ap = argparse.ArgumentParser(); ap.add_argument("room"); ap.add_argument("plate"); ap.add_argument("out"); ap.add_argument("--mode", required=True, choices=["day", "night"])
ap.add_argument("--ss", type=float, default=0); ap.add_argument("--t", type=float, default=0); ap.add_argument("--plate-ss", type=float, default=0); ap.add_argument("--still")
ap.add_argument("--p-shift", type=float, default=0, help="сдвиг времени источника до общего хода камеры p (ночь: +0.5)"); ap.add_argument("--p0", type=float, default=1.3); ap.add_argument("--rate", type=float, default=1.6, help="секунд вида за секунду исходника")
a = ap.parse_args(); W, H, FPS = 1080, 1920, 30
def glass(f, mode):
    """маска стекла по панелям: каждая панель отдельной компонентой -> выпуклая оболочка (рамки между панелями остаются), крупные предметы (кот, ёлка) вычитаются"""
    s = cv2.resize(f, (W // 2, H // 2), interpolation=cv2.INTER_AREA); hsv = cv2.cvtColor(s, cv2.COLOR_BGR2HSV); v = hsv[..., 2].astype(np.float32)
    bb, gg, rr = [s[..., i].astype(np.float32) for i in (0, 1, 2)]
    if mode == "day": core = (v > 150) & (hsv[..., 1] < 70); protect = (v < 70)
    else: core = (bb >= rr - 6) & (bb >= gg - 6) & (v > 10); protect = ((rr - bb) > 14) | (v > 120)
    m = core.astype(np.uint8); m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE); out = np.zeros_like(m)
    for c in cs:
        if cv2.contourArea(c) > 0.006 * m.size: cv2.fillPoly(out, [cv2.convexHull(c)], 1)
    big = cv2.morphologyEx(protect.astype(np.uint8), cv2.MORPH_OPEN, np.ones((21, 21), np.uint8))
    return out.astype(np.float32) * (1 - cv2.GaussianBlur(big.astype(np.float32), (0, 0), 2))
def box(m):
    ys, xs = np.where(m > 0.5)
    return (xs.min(), ys.min(), xs.max(), ys.max()) if len(xs) > 500 else None
cap = cv2.VideoCapture(a.room); pcap = cv2.VideoCapture(a.plate); pfps = pcap.get(cv2.CAP_PROP_FPS); pn = int(pcap.get(cv2.CAP_PROP_FRAME_COUNT))
cap.set(cv2.CAP_PROP_POS_FRAMES, int(a.ss * FPS)); n = int((a.t or 99) * FPS); sm = None; writer = None
if not a.still: writer = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p", a.out], stdin=subprocess.PIPE)
for i in range(n):
    ok, f = cap.read()
    if not ok: break
    t = a.plate_ss if a.still else max(0.0, a.ss + i / FPS + a.p_shift - a.p0) * a.rate; pcap.set(cv2.CAP_PROP_POS_FRAMES, int(round(t * pfps)) % pn); ok2, p = pcap.read()
    if not ok2 or p is None: pcap.set(cv2.CAP_PROP_POS_FRAMES, 0); ok2, p = pcap.read()
    m_s = glass(f, a.mode); bx = box(m_s)
    if bx is None: out = f
    else:
        bx = np.array(bx, np.float32) * 2; sm = bx if sm is None else sm * 0.8 + bx * 0.2          # сглаживание рамки окна
        x0, y0, x1, y1 = sm; bw, bh = max(x1 - x0, 50), max(y1 - y0, 50); sc = max(bw / p.shape[1], bh / p.shape[0]) * 1.08
        pw, ph = int(p.shape[1] * sc), int(p.shape[0] * sc); pl = cv2.resize(p, (pw, ph), interpolation=cv2.INTER_LANCZOS4); pl = cv2.addWeighted(pl, 1.7, cv2.GaussianBlur(pl, (0, 0), 2.2), -0.7, 0)   # вид 640x360: апскейл + резкость
        canvas = np.zeros((H, W, 3), np.uint8); ox, oy = int((x0 + x1) / 2 - pw / 2), int((y0 + y1) / 2 - ph / 2)
        sx0, sy0, dx0, dy0 = max(0, -ox), max(0, -oy), max(0, ox), max(0, oy); w2 = min(pw - sx0, W - dx0); h2 = min(ph - sy0, H - dy0)
        if w2 > 0 and h2 > 0: canvas[dy0:dy0 + h2, dx0:dx0 + w2] = pl[sy0:sy0 + h2, sx0:sx0 + w2]
        m = cv2.resize(cv2.GaussianBlur(m_s, (0, 0), 2.5), (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
        canvas = canvas.astype(np.float32) * (0.92 if a.mode == "day" else 0.55)
        out = (f.astype(np.float32) * (1 - m) + canvas * m).clip(0, 255).astype(np.uint8)
    if a.still: cv2.imwrite(a.still, out); break
    writer.stdin.write(out.tobytes())
if writer: writer.stdin.close(); writer.wait()
print("готово")
