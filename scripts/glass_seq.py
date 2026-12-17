#!/usr/bin/env python3
"""Маски по кадрам отрезка (штатив): glass_seq.py кадры_dir/ выход.npz  — кадры s_001.png… с шагом 0.5 с (ключевые).
Для каждого ключевого кадра: голова жены (SAM+GrabCut). Статичные предметы — occ_static.npy. Между ключевыми — оптический поток (Farneback).
Результат: ключевые маски 'wife' (N,H,W) uint8."""
import sys, glob, numpy as np, cv2
sys.path.insert(0, __file__.rsplit("/", 1)[0]); import glass_occ
fs = sorted(glob.glob(sys.argv[1] + "/s_*.png")); out = sys.argv[2]; W = []
for i, f in enumerate(fs):
    img = cv2.imread(f); W.append(glass_occ.occ(img, names=["wife"])); print(i, f.split("/")[-1], int(W[-1].sum()), flush=True)
np.savez_compressed(out, wife=np.array(W), files=np.array(fs))
