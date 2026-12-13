#!/usr/bin/env python3
"""Вернуть оригинальную картинку монитора поверх залитого ИИ оранжевым экрана.
usage: restore_screen.py <ai.mp4 720x1280> <оригинал.mp4 1080x1920 того же отрезка> <выход.mp4> [--still N --png файл]
В ИИ-кадре ищется прямоугольная область бледно-оранжевого свечения (экран монитора); в ней пиксели свечения заменяются пикселями оригинала
(подогнанными по сдвигу), а бокал, рука и всё, что отличается от свечения, остаётся от ИИ."""
import argparse, subprocess
import cv2, numpy as np
ap = argparse.ArgumentParser(); ap.add_argument("ai"); ap.add_argument("orig"); ap.add_argument("out"); ap.add_argument("--still", type=int, default=-1); ap.add_argument("--spill-frames", type=int, default=50, help="сколько первых кадров вычищать отблеск экрана на стене (дальше он не нужен, а сдвиг человека даёт артефакты)"); ap.add_argument("--png", default="/tmp/still.png"); a = ap.parse_args()
W, H = 1080, 1920
def screen_mask(ai):
    hsv = cv2.cvtColor(ai, cv2.COLOR_BGR2HSV); h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    glow2 = (((h <= 24) | (h >= 160)) & (s >= 15) & (s <= 215) & (v >= 200)).astype(np.uint8)      # внутри экрана порог мягче: свечение неравномерное
    glow = (((h <= 22) | (h >= 165)) & (s >= 25) & (s <= 215) & (v >= 236)).astype(np.uint8)
    small = cv2.resize(glow, (W // 4, H // 4), interpolation=cv2.INTER_AREA); small = cv2.morphologyEx(small, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    cs, _ = cv2.findContours(small, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE); cs = [c for c in cs if cv2.contourArea(c) >= 120]
    if not cs: return None, glow2
    big = max(cs, key=cv2.contourArea); bx, by, bw, bh = cv2.boundingRect(big); ex = int(0.6 * max(bw, bh))
    grp = [c for c in cs if (lambda r: r[0] < bx + bw + ex and r[0] + r[2] > bx - ex and r[1] < by + bh + ex and r[1] + r[3] > by - ex)(cv2.boundingRect(c))]   # части экрана, разрезанные бокалом
    pts = np.vstack(grp); best = cv2.convexHull(pts); rect = cv2.minAreaRect(best); ra = rect[1][0] * rect[1][1]
    if ra <= 0 or cv2.contourArea(best) / ra < 0.75 or cv2.contourArea(best) < 400: return None, glow2
    quad = np.zeros_like(small); cv2.fillPoly(quad, [best], 1)
    quad = cv2.resize(quad, (W, H), interpolation=cv2.INTER_NEAREST)
    return quad, glow2
last = None; cap_ai = cv2.VideoCapture(a.ai); cap_o = cv2.VideoCapture(a.orig); i = 0
w = None if a.still >= 0 else subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", "30", "-i", "-", "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p", a.out], stdin=subprocess.PIPE)
while True:
    ok1, f = cap_ai.read(); ok2, o = cap_o.read()
    if not ok1 or not ok2: break
    ai = cv2.resize(f, (W, H), interpolation=cv2.INTER_LANCZOS4); out = ai
    if a.still < 0 or i == a.still:
        quad, glow = screen_mask(ai)
        if quad is None and last is not None:                      # экран закрыт бокалом или за краем: берём прошлую рамку с запасом
            quad = np.zeros((H, W), np.uint8); lx0, lx1, ly0, ly1 = last; quad[max(ly0 - 70, 0):ly1 + 70, max(lx0 - 70, 0):lx1 + 70] = 1
        if quad is not None:
            ys, xs = np.where(quad > 0); last = (xs.min(), xs.max(), ys.min(), ys.max()); x0, x1, y0, y1 = max(xs.min() - 40, 0), min(xs.max() + 40, W), max(ys.min() - 40, 0), min(ys.max() + 40, H)
            ga = cv2.cvtColor(ai[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY).astype(np.float32); go = cv2.cvtColor(o[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY).astype(np.float32)
            ga = cv2.Laplacian(cv2.GaussianBlur(ga, (0, 0), 1.2), cv2.CV_32F); go = cv2.Laplacian(cv2.GaussianBlur(go, (0, 0), 1.2), cv2.CV_32F)
            (dx, dy), resp = cv2.phaseCorrelate(go, ga); dx, dy = (dx, dy) if resp > 0.05 and abs(dx) < 25 and abs(dy) < 25 else (0.0, 0.0)
            M = np.float32([[1, 0, -dx], [0, 1, -dy]]); ow = cv2.warpAffine(o, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)     # оригинал, совмещённый с ИИ
            rep = cv2.GaussianBlur(((quad > 0) & (glow > 0)).astype(np.float32), (0, 0), 1.5); rep = cv2.erode(rep, np.ones((3, 3), np.uint8)); rep = cv2.GaussianBlur(rep, (0, 0), 1.0)
            out = (ai.astype(np.float32) * (1 - rep[..., None]) + ow.astype(np.float32) * rep[..., None]).clip(0, 255).astype(np.uint8)
            # отблеск «света от экрана» на стене: вычитаем плавную разницу ИИ-кадра и оригинала там, где это серая стена (насыщенный бокал и резкие края не трогаем)
            ry0, ry1, rx0, rx1 = max(last[2] - 560, 0), max(last[2] - 12, 1), max(last[0] - 360, 0), min(last[1] + 360, W)   # только стена над монитором
            ac = out[ry0:ry1, rx0:rx1].astype(np.float32); oc = ow[ry0:ry1, rx0:rx1].astype(np.float32); d = ac - oc
            dl = cv2.GaussianBlur(d, (0, 0), 28); edge = cv2.GaussianBlur(np.abs(d - dl).mean(2), (0, 0), 10)
            ha = cv2.cvtColor(out[ry0:ry1, rx0:rx1], cv2.COLOR_BGR2HSV); ho = cv2.cvtColor(ow[ry0:ry1, rx0:rx1], cv2.COLOR_BGR2HSV)
            wall = ((ho[..., 1] < 80) & (ha[..., 1] < 235) & (ho[..., 2] > 60)).astype(np.float32); wall = cv2.GaussianBlur(cv2.erode(wall, np.ones((9, 9), np.uint8)), (0, 0), 8)
            fade = min(1.0, max(0.0, (a.spill_frames - i) / 15.0)); wgt = np.clip(1.0 - edge / 40.0, 0, 1) * wall * fade
            if fade > 0: out[ry0:ry1, rx0:rx1] = (ac - dl * wgt[..., None]).clip(0, 255).astype(np.uint8)
    if a.still >= 0:
        if i == a.still: cv2.imwrite(a.png, out); break
    else: w.stdin.write(out.tobytes())
    i += 1
if w: w.stdin.close(); w.wait()
print("готово", i)
