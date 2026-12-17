#!/usr/bin/env python3
"""Чёткая маска стекла (штатив): glass_mask2.py выход.png кадр1.png кадр2.png ...
Верх/лево/право каждой створки — прямые линии (fitLine по контуру MobileSAM), низ (принтер, голова) — пересечение SAM-масок по кадрам + сглаживание.
Отражения не восстанавливаем (решение Артура): стекло заменяется целиком."""
import sys, numpy as np, cv2
from ultralytics import SAM
out = sys.argv[1]; frames = [cv2.imread(p) for p in sys.argv[2:]]
sam = SAM("mobile_sam.pt")
panes = {"L": [(440, 450), (440, 650), (390, 380), (300, 600)], "R": [(780, 450), (800, 600), (800, 800), (700, 400)]}
H, W = frames[0].shape[:2]; YCUT = 840  # выше — окклюзий нет (принтер начинается ~830)
final = np.zeros((H, W), np.uint8)
def sam_mask(img, pts):
    r = sam(img, points=[[list(p) for p in pts]], labels=[[1] * len(pts)], verbose=False)[0]
    return r.masks.data[0].cpu().numpy().astype(np.uint8)
def fill_holes(m):
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
    cnt, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); f = np.zeros_like(m); cv2.drawContours(f, cnt, -1, 1, -1); return f
for k, pts in panes.items():
    ms = [fill_holes(sam_mask(f, pts)) for f in frames]; inter = np.minimum.reduce(ms)
    cnt, _ = cv2.findContours(ms[0], cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); c = max(cnt, key=cv2.contourArea)[:, 0, :]
    x0, y0, bw, bh = cv2.boundingRect(c.reshape(-1, 1, 2)); x1, y1 = x0 + bw, y0 + bh; free = c[c[:, 1] < YCUT - 40]
    fit = lambda p: cv2.fitLine(p.astype(np.float32), cv2.DIST_HUBER, 0, .01, .01).ravel()
    # края: точки контура в 6% от bbox
    left = free[free[:, 0] < x0 + 0.04 * (x1 - x0)]; right = free[free[:, 0] > x1 - 0.04 * (x1 - x0)]; top = free[free[:, 1] < y0 + 0.03 * (y1 - y0)]
    def xat(l, y): vx, vy, px, py = l; return px + (y - py) * vx / vy
    def yat(l, x): vx, vy, px, py = l; return py + (x - px) * vy / vx
    L, R, T = fit(left), fit(right), fit(top)
    poly = np.array([[xat(L, y0), yat(T, xat(L, y0))], [xat(R, y0), yat(T, xat(R, y0))], [xat(R, y1), y1], [xat(L, y1), y1]], np.int32)
    quad = np.zeros((H, W), np.uint8); cv2.fillPoly(quad, [poly], 1)
    low = cv2.medianBlur((inter * 255).astype(np.uint8), 15) > 127
    up = quad.copy(); up[YCUT:, :] = 0; lo = quad & low; lo[:YCUT, :] = 0
    final |= quad   # весь четырёхугольник створки; предметы перед стеклом вычитаются отдельно (glass_occ)
    print(k, "bbox", x0, y0, x1, y1)
final = cv2.morphologyEx(final, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
cv2.imwrite(out, final * 255)
img = frames[0].copy(); cnt, _ = cv2.findContours(final, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); cv2.drawContours(img, cnt, -1, (0, 255, 0), 2)
cv2.imwrite(out.replace(".png", "_ov.jpg"), img[300:1100, 200:1050])
