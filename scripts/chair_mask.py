#!/usr/bin/env python3
"""Неподвижная маска кресла жены (спинка + подушка): chair_mask.py кадр.png выход.npy
MobileSAM по точкам на спинке и подушке + GrabCut по краю, +2 px. Кресло в ролике не двигается, голова над ним в маску не входит."""
import sys, numpy as np, cv2
sys.path.insert(0, __file__.rsplit("/", 1)[0]); import glass_occ
img = cv2.imread(sys.argv[1])
pos = [(760, 1000), (880, 997), (960, 1008), (850, 1075), (800, 1045)]; neg = [(820, 940), (860, 925), (700, 960)]
m = glass_occ.one(img, pos, neg); m[:960, :] = 0; m = glass_occ.refine(img, m, 6); m = cv2.dilate(m, np.ones((5, 5), np.uint8))
np.save(sys.argv[2], m); print("пикселей", int(m.sum()))
