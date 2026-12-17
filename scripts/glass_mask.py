#!/usr/bin/env python3
"""Маска стекла окна (штатив, окно неподвижно): glass_mask.py кадр.png выход_маска.png [--box x0,y0,x1,y1]
MobileSAM по точкам внутри стёкол; рамки/шторы/подоконник исключаются. Результат — белое = стекло."""
import sys, numpy as np, cv2
from ultralytics import SAM
img = cv2.imread(sys.argv[1]); out = sys.argv[2]
m = SAM("mobile_sam.pt")
panes = {"L": [(440, 450), (440, 650), (390, 380)], "R": [(780, 450), (800, 600), (800, 800)]}
acc = np.zeros(img.shape[:2], np.uint8)
for k, pts in panes.items():
    r = m(img, points=[[list(p) for p in pts]], labels=[[1] * len(pts)], verbose=False)[0]
    mk = r.masks.data[0].cpu().numpy().astype(np.uint8)
    print(k, mk.sum()); acc |= mk
cv2.imwrite(out, acc * 255)
ov = img.copy(); ov[acc > 0] = (0.5 * ov[acc > 0] + 0.5 * np.array([0, 255, 0])).astype(np.uint8)
cv2.imwrite(out.replace(".png", "_ov.jpg"), ov[150:1150, :])
