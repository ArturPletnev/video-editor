#!/usr/bin/env python3
"""Удлинить донышко бутылки на N пикселей (скруглённо, цветом соседнего стекла): champ_bottle_base.py bottle_rgba.png выход.png [N=8]"""
import sys, numpy as np, cv2
src = cv2.imread(sys.argv[1], cv2.IMREAD_UNCHANGED); N = int(sys.argv[3]) if len(sys.argv) > 3 else 8
a = src[:, :, 3].astype(np.float32) / 255; out = src.copy(); mk = a > 0.5
ys = np.where(mk.any(1))[0]; xl = {y: np.where(mk[y])[0].min() for y in ys}
y0, y1 = ys.min(), ys.max(); yc = (y0 + y1) / 2; hh = (y1 - y0) / 2 + 1
for y in ys:
    w = int(round(N * np.sqrt(max(0.0, 1 - ((y - yc) / hh) ** 2))))      # скругление по высоте
    x = xl[y]; col = src[y, x + 3, :3] if x + 3 < src.shape[1] else src[y, x, :3]
    for k in range(1, w + 1):
        out[y, x - k, :3] = (col * (1 - 0.15 * k / max(w, 1))).astype(np.uint8); out[y, x - k, 3] = 255
al = cv2.GaussianBlur(out[:, :, 3], (3, 3), 0); out[:, :, 3] = al
cv2.imwrite(sys.argv[2], out); print("rows", len(ys), "N", N)
