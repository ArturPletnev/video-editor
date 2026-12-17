#!/usr/bin/env python3
"""Вырезать бутылку из кадра (MobileSAM по точкам): champ_bottle.py кадр.png выход_rgba.png [--pos x,y ...]"""
import sys, numpy as np, cv2
from ultralytics import SAM
img = cv2.imread(sys.argv[1]); m = SAM("mobile_sam.pt")
pos = [(250, 325), (300, 330), (335, 322), (280, 345)]; neg = [(215, 345), (222, 335), (225, 372)]
r = m(img, points=[[list(p) for p in pos + neg]], labels=[[1] * len(pos) + [0] * len(neg)], verbose=False)[0]
mk = r.masks.data[0].cpu().numpy().astype(np.uint8)
mk = cv2.resize(mk, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_NEAREST) if mk.shape != img.shape[:2] else mk
mk = cv2.morphologyEx(mk, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
a = cv2.GaussianBlur(mk * 255, (3, 3), 0)
cv2.imwrite(sys.argv[2], np.dstack([img, a]))
ov = img.copy(); ov[mk > 0] = (0.5 * ov[mk > 0] + 0.5 * np.array([0, 255, 0])).astype(np.uint8)
cv2.imwrite(sys.argv[2].replace(".png", "_ov.png"), cv2.resize(ov[290:390, 190:370], None, fx=5, fy=5))
print("px", int(mk.sum()))
