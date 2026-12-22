#!/usr/bin/env python3
"""Ролик «Стич подглядывает»: цельный настоящий дубль 9–25,3 с, поверх него слой Стича из ИИ-вставки (projects/st/s1_ai.mp4).
Стич появляется, пока Артур работает, и прячется в картину в момент поворота головы, два раза. Слой берётся только там, где ИИ-кадр
отличается от настоящего (маска), и подстраивается под лёгкое дрожание камеры (фазовая корреляция). Выход: projects/st/v3.mp4 (без звука)."""
import subprocess, numpy as np, cv2, sys
SRC = "projects/st/real_full.mkv"; AI = "projects/st/s1_ai.mp4"; RIN = "projects/st/s1_in.mp4"
T0, T1 = 0.0, 28.0; W, H = 1080, 1920; X0, X1, Y0, Y1 = 0, 520, 330, 1380
def frames(path, w, h, ss=None, t=None):
    cmd = ["ffmpeg", "-v", "error"] + (["-ss", str(ss)] if ss is not None else []) + (["-t", str(t)] if t else []) + ["-i", path, "-vf", f"fps=30,scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE); n = w * h * 3
    while (b := p.stdout.read(n)) and len(b) == n: yield np.frombuffer(b, np.uint8).reshape(h, w, 3)
crop = lambda f: f[Y0:Y1, X0:X1]
L = [crop(f).copy() for f in frames(AI, W, H)]; R = [crop(f).copy() for f in frames(RIN, W, H)]
n = min(len(L), len(R)); print("слой", n, "кадров")
bl = lambda a: cv2.GaussianBlur(a, (0, 0), 5)
M = []
for i in range(n):
    d = np.abs(bl(L[i]).astype(np.int16) - bl(R[i]).astype(np.int16)).max(2); m = (d > 45).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)); k, lab, st, _ = cv2.connectedComponentsWithStats(m)
    keep = np.zeros_like(m)
    for j in range(1, k):
        if st[j, cv2.CC_STAT_AREA] >= 3000: keep[lab == j] = 1
    keep = cv2.dilate(keep, np.ones((21, 21), np.uint8)); M.append(cv2.GaussianBlur(keep.astype(np.float32), (0, 0), 6))
ref = cv2.cvtColor(R[60], cv2.COLOR_BGR2GRAY).astype(np.float32); win = cv2.createHanningWindow(ref.shape[::-1], cv2.CV_32F)
E = [cv2.phaseCorrelate(ref, cv2.cvtColor(r, cv2.COLOR_BGR2GRAY).astype(np.float32), win)[0] for r in R]  # сдвиг каждого кадра слоя относительно опорного
def lt(t):  # время слоя (с) для времени ИСХОДНОГО видео (без вырезок). Артур: 8 с чуть выглядывает, 10 пропал, 12 вылезает, 14–15 прячется перед поворотом головы (~14,6)
    if 8.0 <= t < 8.9: return (t - 8.0) * 0.5                 # чуть выглядывает: только голова из холста
    if 8.9 <= t < 9.65: return 0.45 + 0.04 * np.sin((t - 8.9) * 5)
    if 9.65 <= t < 10.0: return 0.45 * (1 - (t - 9.65) / 0.35)
    if 12.0 <= t < 14.2: return (t - 12.0)
    if 14.2 <= t < 14.6: return 2.2 * (1 - (t - 14.2) / 0.4)
    return None
out = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", "30", "-i", "-", "-c:v", "libx264", "-crf", "14", "-preset", "medium", "-pix_fmt", "yuv420p", "projects/st/v6.mp4"], stdin=subprocess.PIPE)
for k, f in enumerate(frames(SRC, W, H, T0, T1 - T0)):
    t = T0 + k / 30; l = lt(t); f = f.copy()
    if l is not None:
        i = min(n - 1, int(round(l * 30))); g = cv2.cvtColor(crop(f), cv2.COLOR_BGR2GRAY).astype(np.float32)
        (dx, dy), _ = cv2.phaseCorrelate(ref, g, win)
        dx -= E[i][0]; dy -= E[i][1]; A = np.float32([[1, 0, dx], [0, 1, dy]]); sz = (X1 - X0, Y1 - Y0)
        lay = cv2.warpAffine(L[i], A, sz, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); al = cv2.warpAffine(M[i], A, sz)[..., None]
        f[Y0:Y1, X0:X1] = (f[Y0:Y1, X0:X1] * (1 - al) + lay * al).astype(np.uint8)
        if k % 15 == 0: print(f"t={t:.1f} слой {l:.2f} сдвиг {dx:.1f},{dy:.1f}", flush=True)
    out.stdin.write(f.tobytes())
out.stdin.close(); out.wait(); print("ГОТОВО")
