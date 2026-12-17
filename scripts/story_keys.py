#!/usr/bin/env python3
"""Ключевые маски людей для сцен, где головы заходят в стекло: story_keys.py исходник.mp4 t0 t1 шаг выход.npz
Для каждого ключевого кадра: статичные предметы + люди (YOLO-seg+GrabCut, отражения отброшены). Хранит серые кадры (1/2) для оптического потока."""
import sys, numpy as np, cv2
sys.path.insert(0, __file__.rsplit("/", 1)[0]); import glass_occ
src, t0, t1, step, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
cap = cv2.VideoCapture(src); ts, masks, grays = [], [], []
t = t0
while t <= t1 + 1e-6:
    cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000); ok, fr = cap.read()
    if not ok: break
    m = glass_occ.persons(fr); ts.append(t); masks.append(np.packbits(m.astype(bool), axis=None)); grays.append(cv2.resize(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY), None, fx=.5, fy=.5))
    print(round(t, 2), int(m.sum()), flush=True); t += step
np.savez_compressed(out, t=np.array(ts), m=np.array(masks), g=np.array(grays), shape=np.array(fr.shape[:2]))
