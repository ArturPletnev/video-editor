#!/usr/bin/env python3
"""Дополнить маску бутылки тёмным донышком за пальцами: champ_bottle_fix.py кадр.png bottle_rgba.png выход.png"""
import sys, numpy as np, cv2
img = cv2.imread(sys.argv[1]); rgba = cv2.imread(sys.argv[2], cv2.IMREAD_UNCHANGED)
mk = (rgba[:, :, 3] > 128).astype(np.uint8)
hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
H, S, V = hsv[:, :, 0].astype(int), hsv[:, :, 1].astype(int), hsv[:, :, 2].astype(int)
box = np.zeros(mk.shape, np.uint8); box[322:368, 218:262] = 1
dark = ((V < 75) & box.astype(bool)).astype(np.uint8)       # тёмное стекло донышка
skin = ((H < 25) | (H > 165)) & (S > 60) & (V > 90)           # кожа пальцев
add = dark.copy(); add[skin] = 0
cand = cv2.morphologyEx(add | mk, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
cand = cv2.morphologyEx(cand, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
n, lab, st, _ = cv2.connectedComponentsWithStats(cand)
k = 1 + np.argmax(st[1:, 4]); cand = (lab == k).astype(np.uint8)
a = cv2.GaussianBlur(cand * 255, (3, 3), 0)
cv2.imwrite(sys.argv[3], np.dstack([img, a]))
ov = img.copy(); ov[cand > 0] = (0.5 * ov[cand > 0] + 0.5 * np.array([0, 255, 0])).astype(np.uint8)
cv2.imwrite(sys.argv[3].replace(".png", "_ov.png"), cv2.resize(ov[290:390, 190:370], None, fx=5, fy=5)); print(int(cand.sum()))
