#!/usr/bin/env python3
"""Обработка вида за окном без ИИ + подмешивание ИИ-кадров только в окно.
usage: window_fx.py <вход 1080x1920.mp4> <выход.mp4> --mode day|night [--ai ai.mp4 --ai-start СЕК --ai-len СЕК]
day: дымка в окне (дом растворяется, деревья остаются). night: окно затемняется, лишние огни гасятся.
--ai: в диапазоне [ai-start, ai-start+ai-len) окно берётся из ИИ-клипа (720p, растягивается), остальное из оригинала (резкость 1080p сохраняется)."""
import argparse, subprocess, sys
import cv2, numpy as np
ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("out"); ap.add_argument("--mode", required=True, choices=["day", "night"])
ap.add_argument("--ai"); ap.add_argument("--ai-start", type=float, default=0); ap.add_argument("--ai-len", type=float, default=0)
ap.add_argument("--blur", type=float, default=0, help="сигма размытия окна (px), 0 = без размытия"); ap.add_argument("--fill-top", type=float, default=0, help="с этой секунды маска окна достаёт до верха кадра (дворовый ракурс, окно обрезано)"); ap.add_argument("--top-from", type=float, default=0, help="с этой секунды верх кадра уходит в дымку (день) или в темноту (ночь): прячет дом на дворовом ракурсе"); ap.add_argument("--top-h", type=float, default=0.50); ap.add_argument("--haze", type=float, default=0.82); ap.add_argument("--dark", type=float, default=0.70); ap.add_argument("--ss", type=float, default=0); ap.add_argument("--t", type=float, default=0)
a = ap.parse_args()
W, H, FPS = 1080, 1920, 30
CUR_T = [0.0]
def window_mask(f, mode):
    s = cv2.resize(f, (W // 2, H // 2), interpolation=cv2.INTER_AREA); hsv = cv2.cvtColor(s, cv2.COLOR_BGR2HSV); v = hsv[..., 2].astype(np.float32)
    if mode == "day": m = ((v > 150) & (hsv[..., 1] < 70)).astype(np.uint8)
    else:
        b, r = s[..., 0].astype(np.float32), s[..., 2].astype(np.float32); m = ((b >= r - 6) & (v > 18)).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((45, 45), np.uint8))
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE); out = np.zeros_like(m)
    for c in cs:
        if cv2.contourArea(c) > 0.012 * m.size: cv2.drawContours(out, [c], -1, 1, -1)
    if mode == "day": out = out * np.clip((v - 18) / 32, 0, 1)      # тёмные предметы (шторка) в маску не попадают
    if a.fill_top and CUR_T[0] >= a.fill_top:
        has = out > 0.5; first = has.argmax(0); cols = has.any(0) & (first < 0.45 * out.shape[0])
        out = np.maximum(out, ((np.arange(out.shape[0])[:, None] < first[None, :]) & cols[None, :]).astype(out.dtype))
    out = cv2.GaussianBlur(out.astype(np.float32), (0, 0), 5.5)
    return cv2.resize(out, (W, H), interpolation=cv2.INTER_LINEAR).clip(0, 1)
def proc(f, mode, ai=None):
    m = window_mask(f, mode); ff = f.astype(np.float32)
    if a.blur > 0 and ai is None:
        ys = np.where(m.max(1) > 0.5)[0]; y0, y1 = (ys.min(), ys.max()) if len(ys) else (0, H); yn = np.clip((np.arange(H) - y0) / max(y1 - y0, 1), 0, 1)[:, None, None]
        sm = cv2.resize(ff, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
        strong = cv2.resize(cv2.GaussianBlur(sm, (0, 0), a.blur / 2), (W, H), interpolation=cv2.INTER_LINEAR); mild = cv2.resize(cv2.GaussianBlur(sm, (0, 0), a.blur / 8), (W, H), interpolation=cv2.INTER_LINEAR)
        w = np.clip(1.25 - 1.4 * yn, 0, 1); bl = strong * w + mild * (1 - w)
        if mode == "day": bl = bl * 0.85 + np.array([228, 230, 232], np.float32) * 0.15
        else:
            k = (0.16 + 0.30 * yn); d = 255 * (1 - np.exp(-bl * k / 55)) * 0.55; bl = np.minimum(d, bl * k)
        out = ff * (1 - m[..., None]) + bl * m[..., None]
        return out.clip(0, 255).astype(np.uint8)
    if ai is not None: out = ff * (1 - m[..., None]) + ai.astype(np.float32) * m[..., None]
    elif mode == "day":
        ys = np.where(m.max(1) > 0.5)[0]; y0, y1 = (ys.min(), ys.max()) if len(ys) else (0, H); yn = np.clip((np.arange(H) - y0) / max(y1 - y0, 1), 0, 1)
        al = (a.haze * (1.15 - 0.5 * yn))[:, None] * m; haze = np.array([228, 230, 232], np.float32)
        out = ff * (1 - al[..., None]) + haze * al[..., None]
    else:
        ys = np.where(m.max(1) > 0.5)[0]; y0, y1 = (ys.min(), ys.max()) if len(ys) else (0, H); yn = np.clip((np.arange(H) - y0) / max(y1 - y0, 1), 0, 1)
        k = (0.16 + 0.30 * yn)[:, None, None]                      # сверху темнее: там огни дома
        d = 255 * (1 - np.exp(-ff * k / 55)) * 0.55
        out = ff * (1 - m[..., None]) + np.minimum(d, ff * k) * m[..., None]
    return out.clip(0, 255).astype(np.uint8)
cap = cv2.VideoCapture(a.src); n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); n0 = int(a.ss * FPS)
if a.t: n = min(n, n0 + int(a.t * FPS))
cap.set(cv2.CAP_PROP_POS_FRAMES, n0)
ai_cap = cv2.VideoCapture(a.ai) if a.ai else None
ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "14", "-preset", "medium", "-pix_fmt", "yuv420p", a.out], stdin=subprocess.PIPE)
for i in range(n0, n):
    ok, f = cap.read()
    if not ok: break
    t = i / FPS; ai = None; CUR_T[0] = t
    if ai_cap is not None and a.ai_start <= t < a.ai_start + a.ai_len:
        ai_cap.set(cv2.CAP_PROP_POS_FRAMES, int(round((t - a.ai_start) * FPS))); ok2, g = ai_cap.read()
        if ok2:
            ai = cv2.resize(g, (W, H), interpolation=cv2.INTER_CUBIC)
            fade = min(1.0, (t - a.ai_start) / 0.25, (a.ai_start + a.ai_len - t) / 0.25)     # плавный вход/выход ИИ-кадров
    o = proc(f, a.mode, ai)
    if a.top_from and t >= a.top_from:
        al = np.clip((a.top_h * H - np.arange(H)) / (0.3 * H), 0, 1) * 0.93; col = np.array([234, 233, 230] if a.mode == "day" else [22, 16, 12], np.float32)   # BGR
        o = (o.astype(np.float32) * (1 - al[:, None, None]) + col * al[:, None, None]).astype(np.uint8)
    if ai is not None and fade < 1.0: o = (proc(f, a.mode).astype(np.float32) * (1 - fade) + o.astype(np.float32) * fade).astype(np.uint8)
    ff.stdin.write(o.tobytes())
ff.stdin.close(); ff.wait(); print("готово", a.out)
