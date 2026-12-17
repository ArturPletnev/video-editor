#!/usr/bin/env python3
"""Вклейка вида в стекло: comp(frame, alpha, quad, view). alpha — маска стекла кадра (glass_final.final), quad — прямоугольники створок
(для габаритов), view — картинка вида. Вид растягивается на габариты стекла с запасом 14 px по краям (реплика края), чтобы тёмная кромка у рамы тоже закрылась."""
import numpy as np, cv2
PAD = 14
def plate_for(frame, quad, view, crop=(100, 60, 905, 925)):
    v = view if crop is None else view[crop[1]:crop[3], crop[0]:crop[2]]
    ys, xs = np.where(quad > 0); bx0, by0, bx1, by1 = xs.min() - PAD, ys.min() - PAD, xs.max() + 1 + PAD, ys.max() + 1 + 40
    r = cv2.resize(v, (bx1 - bx0, by1 - by0), interpolation=cv2.INTER_AREA if v.shape[1] > bx1 - bx0 else cv2.INTER_CUBIC)
    plate = np.zeros_like(frame); H, W = frame.shape[:2]
    X0, Y0, X1, Y1 = max(bx0, 0), max(by0, 0), min(bx1, W), min(by1, H); plate[Y0:Y1, X0:X1] = r[Y0 - by0:Y1 - by0, X0 - bx0:X1 - bx0]; return plate
def comp(frame, alpha, plate): return (frame * (1 - alpha) + plate * alpha).astype(np.uint8)
