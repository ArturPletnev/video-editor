#!/usr/bin/env python3
"""Чистка края маски: clean_edges.py <папка с alpha.mkv и fgr.mkv> [--lo 0.30] [--hi 0.92] [--erode 1]
Пишет alpha2.mkv и fgr2.mkv в ту же папку. 1) маска стягивается (smoothstep lo..hi + эрозия), 2) цвет краевых пикселей
заменяется цветом ближайшей внутренней области (нормированная свёртка), чтобы не оставалось светлой каймы от старого фона."""
import subprocess, sys, pathlib, numpy as np, cv2
d = pathlib.Path(sys.argv[1]); arg = lambda k, v: float(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else v
LO, HI, ER = arg("--lo", 0.30), arg("--hi", 0.92), int(arg("--erode", 1)); W, H = 1080, 1920
rd = lambda f, pix: subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(d / f), "-f", "rawvideo", "-pix_fmt", pix, "-"], stdout=subprocess.PIPE)
wr = lambda f, pix: subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", pix, "-s", f"{W}x{H}", "-r", "30", "-i", "-", "-c:v", "ffv1", str(d / f)], stdin=subprocess.PIPE)
ra, rf, wa, wf = rd("alpha.mkv", "gray"), rd("fgr.mkv", "rgb24"), wr("alpha2.mkv", "gray"), wr("fgr2.mkv", "rgb24")
k3 = np.ones((3, 3), np.uint8); k7 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)); n = 0; h2, w2 = H // 2, W // 2
while True:
    ba, bf = ra.stdout.read(W * H), rf.stdout.read(W * H * 3)
    if len(ba) < W * H or len(bf) < W * H * 3: break
    a = np.frombuffer(ba, np.uint8).reshape(H, W).astype(np.float32) / 255
    f = np.frombuffer(bf, np.uint8).reshape(H, W, 3).astype(np.float32) / 255
    a = np.clip((a - LO) / (HI - LO), 0, 1); a = a * a * (3 - 2 * a)
    if ER: a = cv2.erode(a, k3, iterations=ER)
    a = cv2.GaussianBlur(a, (0, 0), 0.7)
    core = cv2.erode((a > 0.97).astype(np.uint8), k7).astype(np.float32)         # «чистая» внутренность
    s = cv2.resize(core, (w2, h2), interpolation=cv2.INTER_AREA); fs = cv2.resize(f * core[..., None], (w2, h2), interpolation=cv2.INTER_AREA)
    num = cv2.GaussianBlur(fs, (0, 0), 5); den = cv2.GaussianBlur(s, (0, 0), 5)[..., None]
    ext = cv2.resize(num / np.maximum(den, 1e-4), (W, H), interpolation=cv2.INTER_LINEAR); has = cv2.resize(den, (W, H), interpolation=cv2.INTER_LINEAR)
    use = ((1 - core) * np.clip(has * 12, 0, 1))[..., None]
    f2 = f * (1 - use) + ext * use
    wa.stdin.write((a * 255).astype(np.uint8).tobytes()); wf.stdin.write((np.clip(f2, 0, 1) * 255).astype(np.uint8).tobytes()); n += 1
    if n % 100 == 0: print(n, flush=True)
for w in (wa, wf): w.stdin.close(); w.wait()
print("готово", n)
