#!/usr/bin/env python3
"""Подстановка вида в окно с маской стекла от нейросети-сегментатора (MobileSAM): точные края панелей, рам, ёлки и кота.
usage: window_plate4.py <комната.mp4> <вид.mp4> <выход.mp4> --mode day|night [--ss --t --p-shift --p0 --rate --stills 2.5,4.5 --outdir папка --key 3]
Рамки панелей для сегментатора берутся из отслеживания камеры (общая панорамная маска) и из цветового поиска стекла. Сегментатор считается на каждом --key кадре,
между ними маска переносится по движению камеры (сглаживается). Края ёлки и кота уточняются мягким матом по яркости. Вид привязан к окну сдвигом (далёкий пейзаж не масштабируется)."""
import argparse, subprocess
import cv2, numpy as np
from ultralytics import SAM
ap = argparse.ArgumentParser(); ap.add_argument("room"); ap.add_argument("plate"); ap.add_argument("out"); ap.add_argument("--mode", required=True, choices=["day", "night"])
ap.add_argument("--ss", type=float, default=0); ap.add_argument("--t", type=float, default=10); ap.add_argument("--p-shift", type=float, default=0); ap.add_argument("--p0", type=float, default=1.3)
ap.add_argument("--rate", type=float, default=1.8); ap.add_argument("--stills", default=""); ap.add_argument("--outdir", default="/tmp"); ap.add_argument("--key", type=int, default=3); ap.add_argument("--pano-th", type=float, default=0.4); ap.add_argument("--grow", type=int, default=0, help="нарастить маску стекла на N пикселей (убирает полоски оригинала у рам)"); ap.add_argument("--cache", default=""); a = ap.parse_args()
W, H, FPS = 1080, 1920, 30; w, h = W // 2, H // 2; n = int(a.t * FPS)
def parts(f):
    s = f if f.shape[1] == w else cv2.resize(f, (w, h), interpolation=cv2.INTER_AREA); hsv = cv2.cvtColor(s, cv2.COLOR_BGR2HSV); v = hsv[..., 2].astype(np.float32)
    bb, gg, rr = [s[..., i].astype(np.float32) for i in (0, 1, 2)]
    if a.mode == "day": core = (v > 150) & (hsv[..., 1] < 70); protect = (v < 70)
    else: core = (bb >= rr - 6) & (bb >= gg - 6) & (v > 10); protect = ((rr - bb) > 14) | (v > 120)
    m = core.astype(np.uint8); m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE); hull = np.zeros_like(m); boxes = []
    for c in cs:
        if cv2.contourArea(c) > 0.006 * m.size: cv2.fillPoly(hull, [cv2.convexHull(c)], 1); x, y, bw, bh = cv2.boundingRect(c); boxes.append([2 * x, 2 * y, 2 * (x + bw), 2 * (y + bh)])
    big = cv2.morphologyEx(protect.astype(np.uint8), cv2.MORPH_OPEN, np.ones((21, 21), np.uint8))
    return hull.astype(np.float32), big, boxes
def stream():
    cap = cv2.VideoCapture(a.room); cap.set(cv2.CAP_PROP_POS_FRAMES, int(a.ss * FPS))
    for i in range(n):
        ok, f = cap.read()
        if not ok: break
        yield i, f
# --- проход 1: отслеживание (подобие кадра к кадру, цепочка к первому кадру)
Ms = [np.eye(3)]; prev = None
for i, f in stream():
    g = cv2.cvtColor(cv2.resize(f, (w, h), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
    if prev is not None:
        p0 = cv2.goodFeaturesToTrack(prev, 700, 0.01, 10); Hm = None
        if p0 is not None:
            p1, st, _ = cv2.calcOpticalFlowPyrLK(prev, g, p0, None, winSize=(21, 21), maxLevel=3); ok2 = st.ravel() == 1
            if ok2.sum() > 12:
                A, _ = cv2.estimateAffinePartial2D(p1[ok2], p0[ok2], method=cv2.RANSAC, ransacReprojThreshold=3.0)
                if A is not None: Hm = np.vstack([A, [0, 0, 1]])
        Ms.append(Ms[-1] @ (Hm if Hm is not None else np.eye(3)))
    prev = g
N = len(Ms); cor = np.array([[0, 0, 1], [w, 0, 1], [w, h, 1], [0, h, 1]], np.float64).T
pts = np.hstack([(M @ cor)[:2] / (M @ cor)[2] for M in Ms]); x0, y0 = np.floor(pts.min(1)) - 20; x1, y1 = np.ceil(pts.max(1)) + 20
cw, ch = int(min(x1 - x0, 4000)), int(min(y1 - y0, 5000)); T = np.array([[1, 0, -x0], [0, 1, -y0], [0, 0, 1]], np.float64); G = [T @ M for M in Ms]
# --- проход 2: панорамные многоугольники панелей (для рамок-подсказок сегментатору и положения вида)
acc = np.zeros((ch, cw), np.float32); cnt = np.zeros((ch, cw), np.float32)
for i, f in stream():
    if i >= N: break
    hull, big, _ = parts(cv2.resize(f, (w, h), interpolation=cv2.INTER_AREA)); m = hull * (1 - cv2.GaussianBlur(big.astype(np.float32), (0, 0), 2))
    acc += cv2.warpPerspective(m, G[i], (cw, ch)); cnt += cv2.warpPerspective(np.ones((h, w), np.float32), G[i], (cw, ch)) > 0.5
pano = ((acc / np.maximum(cnt, 1)) > a.pano_th) & (cnt >= 3); pano = cv2.morphologyEx(pano.astype(np.uint8), cv2.MORPH_OPEN, np.ones((7, 7), np.uint8)); pano = cv2.morphologyEx(pano, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
cs_, _ = cv2.findContours(pano, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE); polys = [cv2.convexHull(c_).reshape(-1, 2).astype(np.float32) for c_ in cs_ if cv2.contourArea(c_) >= 2500]
ys, xs = np.where(pano > 0); bx0, by0, bx1, by1 = xs.min(), ys.min(), xs.max(), ys.max()
print(f"кадров {N}, холст {cw}x{ch}, панелей {len(polys)}", flush=True)
sam = SAM("mobile_sam.pt")
def iou(b1, b2):
    ix = max(0, min(b1[2], b2[2]) - max(b1[0], b2[0])); iy = max(0, min(b1[3], b2[3]) - max(b1[1], b2[1])); i_ = ix * iy
    return i_ / max(1, (b1[2] - b1[0]) * (b1[3] - b1[1]) + (b2[2] - b2[0]) * (b2[3] - b2[1]) - i_)
def sam_mask(i, f):
    """маска стекла в полукадре (h,w) float для кадра i по рамкам-подсказкам"""
    bx = []
    Cg = np.linalg.inv(G[i])
    for pl in polys:                                                    # рамки панелей из панорамы -> в кадр (полное разрешение)
        q = cv2.perspectiveTransform(pl[None], Cg)[0] * 2; b = [q[:, 0].min(), q[:, 1].min(), q[:, 0].max(), q[:, 1].max()]
        ew, eh = 0.08 * (b[2] - b[0]), 0.08 * (b[3] - b[1]); b = [max(0, b[0] - ew), max(0, b[1] - eh), min(W - 1, b[2] + ew), min(H - 1, b[3] + eh)]
        if (b[2] - b[0]) > 40 and (b[3] - b[1]) > 40: bx.append(b)
    _, _, cb = parts(cv2.resize(f, (w, h), interpolation=cv2.INTER_AREA))
    for b in cb:
        if all(iou(b, e) < 0.5 for e in bx): bx.append(b)              # плюс цветовые рамки, которых нет среди панорамных
    if not bx: return np.zeros((h, w), np.float32)
    r = sam(f, bboxes=[[float(v) for v in b] for b in bx], verbose=False); u = np.zeros((H, W), np.float32)
    if r[0].masks is not None:
        for m in r[0].masks.data.cpu().numpy(): u = np.maximum(u, cv2.resize(m.astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR))
    return cv2.resize(u, (w, h), interpolation=cv2.INTER_AREA)
pcap = cv2.VideoCapture(a.plate); pfps = pcap.get(cv2.CAP_PROP_FPS); pn = int(pcap.get(cv2.CAP_PROP_FRAME_COUNT))
stills = {int(round(float(x) * FPS)) for x in a.stills.split(",") if x}
keys = [i for i in range(0, N, a.key)] + ([N - 1] if (N - 1) % a.key else [])
frames_needed = stills if stills else set(range(N))
frames = {}
if stills:
    for i, f in stream():
        if i in stills: frames[i] = f
# маски на ключевых кадрах (или на пробных)
import os
kmask = {}
if a.cache and os.path.exists(a.cache):
    z = np.load(a.cache); kmask = {int(k): z[k] for k in z.files}
else:
    for i, f in stream():
        if (stills and i in stills) or (not stills and i in keys): kmask[i] = sam_mask(i, f); print("маска", i, flush=True)
    if a.cache: np.savez_compressed(a.cache, **{str(k): v for k, v in kmask.items()})
def mask_at(i):
    if i in kmask: return kmask[i]
    ks = sorted(kmask); lo = max([k for k in ks if k < i], default=None); hi = min([k for k in ks if k > i], default=None)
    def wp(k): return cv2.warpPerspective(kmask[k], np.linalg.inv(G[i]) @ G[k], (w, h), flags=cv2.INTER_LINEAR)       # перенос ключевой маски в кадр i по движению камеры
    if lo is None: return wp(hi)
    if hi is None: return wp(lo)
    t = (i - lo) / (hi - lo); return (1 - t) * wp(lo) + t * wp(hi)
writer = None
if not stills: writer = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p", a.out], stdin=subprocess.PIPE)
S2 = np.diag([2.0, 2.0, 1.0]); bw, bh = bx1 - bx0 + 1, by1 - by0 + 1
for i, f in stream():
    if i >= N: break
    if stills and i not in stills: continue
    t = max(0.0, a.ss + i / FPS + a.p_shift - a.p0) * a.rate; pcap.set(cv2.CAP_PROP_POS_FRAMES, int(round(t * pfps)) % pn); ok2, p = pcap.read()
    if not ok2 or p is None: pcap.set(cv2.CAP_PROP_POS_FRAMES, 0); ok2, p = pcap.read()
    sc = max(bw / p.shape[1], bh / p.shape[0]) * 1.15; pw, ph = int(p.shape[1] * sc), int(p.shape[0] * sc)          # вид шире панорамы окна: хватает на любой кадр
    pl = cv2.resize(p, (pw, ph), interpolation=cv2.INTER_LANCZOS4); pl = cv2.addWeighted(pl, 1.7, cv2.GaussianBlur(pl, (0, 0), 2.2), -0.7, 0)
    canvas = np.zeros((ch, cw, 3), np.uint8); ox, oy = int((bx0 + bx1) / 2 - pw / 2), int((by0 + by1) / 2 - ph / 2)
    sx0, sy0, dx0, dy0 = max(0, -ox), max(0, -oy), max(0, ox), max(0, oy); w2 = min(pw - sx0, cw - dx0); h2 = min(ph - sy0, ch - dy0)
    if w2 > 0 and h2 > 0: canvas[dy0:dy0 + h2, dx0:dx0 + w2] = pl[sy0:sy0 + h2, sx0:sx0 + w2]
    Cf = S2 @ np.linalg.inv(G[i]); pw_ = cv2.warpPerspective(canvas, Cf, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    fh = cv2.resize(f, (w, h), interpolation=cv2.INTER_AREA); _, big, _ = parts(fh); L = cv2.cvtColor(fh, cv2.COLOR_BGR2GRAY).astype(np.float32)
    ms = np.clip(mask_at(i), 0, 1)
    if a.grow > 0: ms = np.clip(cv2.GaussianBlur(cv2.dilate((ms > 0.5).astype(np.float32), np.ones((2 * a.grow + 1, 2 * a.grow + 1), np.uint8)), (0, 0), 1.2), 0, 1)
    inm = ms > 0.5; near = cv2.dilate(big, np.ones((31, 31), np.uint8)) > 0
    gl = inm & ~near; fgm = inm & (big > 0)
    Lg = float(np.median(L[gl])) if gl.sum() > 200 else float(np.median(L[inm])) if inm.sum() else 128.0
    Lf = float(np.median(L[fgm])) if fgm.sum() > 200 else (30.0 if a.mode == "day" else 200.0)
    key = np.clip((L - Lg) / (Lf - Lg if abs(Lf - Lg) > 5 else 5.0), 0, 1)
    core = cv2.erode(big, np.ones((3, 3), np.uint8)).astype(np.float32); band = cv2.dilate(big, np.ones((9, 9), np.uint8)).astype(np.float32)
    fga = cv2.GaussianBlur(np.clip(np.maximum(core, band * key), 0, 1), (0, 0), 1.0)
    mk_h = np.clip((ms - 0.5) * 3.0 + 0.5, 0, 1) * (1 - fga); mk = cv2.GaussianBlur(cv2.resize(mk_h, (W, H), interpolation=cv2.INTER_LINEAR), (0, 0), 0.9)[..., None]
    plf = pw_.astype(np.float32) * (0.92 if a.mode == "day" else 0.55); out = (f.astype(np.float32) * (1 - mk) + plf * mk).clip(0, 255).astype(np.uint8)
    if stills: cv2.imwrite(f"{a.outdir}/{a.mode}_{i / FPS:.1f}.png", out)
    else: writer.stdin.write(out.tobytes())
if writer: writer.stdin.close(); writer.wait()
print("готово", flush=True)
