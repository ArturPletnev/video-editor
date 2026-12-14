#!/usr/bin/env python3
"""Подставить вид (горизонтальный таймлапс) в окно с ОТСЛЕЖИВАНИЕМ камеры (гомография), вид «приклеен» к стеклу и не прыгает.
usage: window_plate3.py <комната.mp4> <вид.mp4> <выход.mp4> --mode day|night [--ss СЕК --t СЕК --p-shift --p0 --rate --stills 2.5,5.0 --outdir папка]
1) LK-трекинг кадров -> цепочка гомографий в координаты первого кадра; 2) панорамная маска стекла (по панелям, медиана по кадрам); 3) вид растягивается на рамку панорамной маски и
проецируется в каждый кадр; кот/ёлка/шторка (крупные тёмные или тёплые предметы) вычитаются покадрово."""
import argparse, math, subprocess
import cv2, numpy as np
ap = argparse.ArgumentParser(); ap.add_argument("room"); ap.add_argument("plate"); ap.add_argument("out"); ap.add_argument("--mode", required=True, choices=["day", "night"])
ap.add_argument("--ss", type=float, default=0); ap.add_argument("--t", type=float, default=10); ap.add_argument("--p-shift", type=float, default=0); ap.add_argument("--p0", type=float, default=1.3)
ap.add_argument("--rate", type=float, default=1.8); ap.add_argument("--stills", default=""); ap.add_argument("--outdir", default="/tmp"); a = ap.parse_args()
W, H, FPS = 1080, 1920, 30; w, h = W // 2, H // 2; n = int(a.t * FPS)
def parts(f):
    s = f if f.shape[1] == w else cv2.resize(f, (w, h), interpolation=cv2.INTER_AREA); hsv = cv2.cvtColor(s, cv2.COLOR_BGR2HSV); v = hsv[..., 2].astype(np.float32)
    bb, gg, rr = [s[..., i].astype(np.float32) for i in (0, 1, 2)]
    if a.mode == "day": core = (v > 150) & (hsv[..., 1] < 70); protect = (v < 70)
    else: core = (bb >= rr - 6) & (bb >= gg - 6) & (v > 10); protect = ((rr - bb) > 14) | (v > 120)
    m = core.astype(np.uint8); m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE); hull = np.zeros_like(m)
    for c in cs:
        if cv2.contourArea(c) > 0.006 * m.size: cv2.fillPoly(hull, [cv2.convexHull(c)], 1)
    big = cv2.morphologyEx(protect.astype(np.uint8), cv2.MORPH_OPEN, np.ones((21, 21), np.uint8))
    return hull.astype(np.float32), cv2.GaussianBlur(big.astype(np.float32), (0, 0), 2)
def stream():
    cap = cv2.VideoCapture(a.room); cap.set(cv2.CAP_PROP_POS_FRAMES, int(a.ss * FPS))
    for i in range(n):
        ok, f = cap.read()
        if not ok: break
        yield i, f
# --- проход 1: трекинг
Ms = [np.eye(3)]; prev = None
for i, f in stream():
    g = cv2.cvtColor(cv2.resize(f, (w, h), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
    if prev is not None:
        p0 = cv2.goodFeaturesToTrack(prev, 700, 0.01, 10)
        Hm = None
        if p0 is not None:
            p1, st, _ = cv2.calcOpticalFlowPyrLK(prev, g, p0, None, winSize=(21, 21), maxLevel=3); ok2 = st.ravel() == 1
            if ok2.sum() > 12:                                                                      # кадр i -> кадр i-1: подобие (сдвиг, масштаб, поворот) без перспективы: вид далёкий
                A, _ = cv2.estimateAffinePartial2D(p1[ok2], p0[ok2], method=cv2.RANSAC, ransacReprojThreshold=3.0)
                if A is not None: Hm = np.vstack([A, [0, 0, 1]])
        Ms.append(Ms[-1] @ (Hm if Hm is not None else np.eye(3)))
    prev = g
N = len(Ms); cor = np.array([[0, 0, 1], [w, 0, 1], [w, h, 1], [0, h, 1]], np.float64).T
pts = np.hstack([(M @ cor)[:2] / (M @ cor)[2] for M in Ms]); x0, y0 = np.floor(pts.min(1)) - 20; x1, y1 = np.ceil(pts.max(1)) + 20
cw, ch = int(min(x1 - x0, 4000)), int(min(y1 - y0, 5000)); T = np.array([[1, 0, -x0], [0, 1, -y0], [0, 0, 1]], np.float64); G = [T @ M for M in Ms]
# --- проход 2: панорамная маска стекла
acc = np.zeros((ch, cw), np.float32); cnt = np.zeros((ch, cw), np.float32)
for i, f in stream():
    if i >= N: break
    hull, prot = parts(cv2.resize(f, (w, h), interpolation=cv2.INTER_AREA)); m = hull * (1 - prot)
    acc += cv2.warpPerspective(m, G[i], (cw, ch)); cnt += cv2.warpPerspective(np.ones((h, w), np.float32), G[i], (cw, ch)) > 0.5
pano = ((acc / np.maximum(cnt, 1)) > 0.5) & (cnt >= 3); pano = cv2.morphologyEx(pano.astype(np.uint8), cv2.MORPH_OPEN, np.ones((7, 7), np.uint8)); pano = cv2.morphologyEx(pano, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
ys, xs = np.where(pano > 0); bx0, by0, bx1, by1 = xs.min(), ys.min(), xs.max(), ys.max()
cs_, _ = cv2.findContours(pano, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE); poly = np.zeros_like(pano)
for c_ in cs_:
    if cv2.contourArea(c_) < 2500: continue
    hl = cv2.convexHull(c_); cv2.fillPoly(poly, [cv2.approxPolyDP(hl, 0.010 * cv2.arcLength(hl, True), True)], 1)       # панель = чёткий многоугольник
pano = poly; ys, xs = np.where(pano > 0); bx0, by0, bx1, by1 = xs.min(), ys.min(), xs.max(), ys.max()
pano_f = cv2.GaussianBlur(pano.astype(np.float32), (0, 0), 0.8)
print(f"кадров {N}, холст {cw}x{ch}, окно {bx0},{by0}-{bx1},{by1}", flush=True)
# --- проход 3: рендер
pcap = cv2.VideoCapture(a.plate); pfps = pcap.get(cv2.CAP_PROP_FPS); pn = int(pcap.get(cv2.CAP_PROP_FRAME_COUNT)); S2 = np.diag([2.0, 2.0, 1.0])
stills = {int(round(float(x) * FPS)) for x in a.stills.split(",") if x}; writer = None
if not stills: writer = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p", a.out], stdin=subprocess.PIPE)
bw, bh = bx1 - bx0 + 1, by1 - by0 + 1
for i, f in stream():
    if i >= N: break
    if stills and i not in stills: continue
    t = max(0.0, a.ss + i / FPS + a.p_shift - a.p0) * a.rate; pcap.set(cv2.CAP_PROP_POS_FRAMES, int(round(t * pfps)) % pn); ok2, p = pcap.read()
    if not ok2 or p is None: pcap.set(cv2.CAP_PROP_POS_FRAMES, 0); ok2, p = pcap.read()
    sc = max(bw / p.shape[1], bh / p.shape[0]) * 1.03; pw, ph = int(p.shape[1] * sc), int(p.shape[0] * sc)
    pl = cv2.resize(p, (pw, ph), interpolation=cv2.INTER_LANCZOS4); pl = cv2.addWeighted(pl, 1.7, cv2.GaussianBlur(pl, (0, 0), 2.2), -0.7, 0)
    canvas = np.zeros((ch, cw, 3), np.uint8); ox, oy = int((bx0 + bx1) / 2 - pw / 2), int((by0 + by1) / 2 - ph / 2)
    sx0, sy0, dx0, dy0 = max(0, -ox), max(0, -oy), max(0, ox), max(0, oy); w2 = min(pw - sx0, cw - dx0); h2 = min(ph - sy0, ch - dy0)
    if w2 > 0 and h2 > 0: canvas[dy0:dy0 + h2, dx0:dx0 + w2] = pl[sy0:sy0 + h2, sx0:sx0 + w2]
    Cf = S2 @ np.linalg.inv(G[i]); pw_ = cv2.warpPerspective(canvas, Cf, (W, H), flags=cv2.INTER_LINEAR); mk = cv2.warpPerspective(pano_f, Cf, (W, H), flags=cv2.INTER_LINEAR)
    fh = cv2.resize(f, (w, h), interpolation=cv2.INTER_AREA); hull, prot = parts(fh)
    Cg = np.linalg.inv(G[i]); poly_h = cv2.warpPerspective(pano_f, Cg, (w, h), flags=cv2.INTER_LINEAR)                  # панели в координатах полукадра
    L = cv2.cvtColor(fh, cv2.COLOR_BGR2GRAY).astype(np.float32); big = cv2.morphologyEx((prot > 0.5).astype(np.uint8), cv2.MORPH_OPEN, np.ones((21, 21), np.uint8))
    near = cv2.dilate(big, np.ones((31, 31), np.uint8)) > 0; inpoly = poly_h > 0.5
    gl = inpoly & ~near; fgm = inpoly & (big > 0)
    Lg = float(np.median(L[gl])) if gl.sum() > 200 else float(np.median(L[inpoly])) if inpoly.sum() else 128.0
    Lf = float(np.median(L[fgm])) if fgm.sum() > 200 else (30.0 if a.mode == "day" else 200.0)
    key = np.clip((L - Lg) / (Lf - Lg if abs(Lf - Lg) > 5 else 5.0), 0, 1)                                              # доля «предмета» в пикселе по яркости
    core = cv2.erode(big, np.ones((3, 3), np.uint8)).astype(np.float32); band = cv2.dilate(big, np.ones((9, 9), np.uint8)).astype(np.float32)
    fga = np.clip(np.maximum(core, band * key), 0, 1); fga = cv2.GaussianBlur(fga, (0, 0), 1.0)
    mk = mk * cv2.resize(1 - fga, (W, H), interpolation=cv2.INTER_LINEAR); mk = np.clip((mk - 0.15) / 0.85, 0, 1)
    plf = pw_.astype(np.float32) * (0.92 if a.mode == "day" else 0.55); out = (f.astype(np.float32) * (1 - mk[..., None]) + plf * mk[..., None]).clip(0, 255).astype(np.uint8)
    if stills: cv2.imwrite(f"{a.outdir}/{a.mode}_{i / FPS:.1f}.png", out)
    else: writer.stdin.write(out.tobytes())
if writer: writer.stdin.close(); writer.wait()
print("готово")
