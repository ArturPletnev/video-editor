#!/usr/bin/env python3
"""Итоговая маска стекла кадра: прямые рёбра створок (mask.png из glass_mask2.py) + расширение на 3 px под тёмную кромку,
минус белая рама (яркая, неокрашенная) и минус предметы перед стеклом (glass_occ). glass_final.final(frame, quad_mask, occ) -> float alpha."""
import numpy as np, cv2
# области, которые Артур велел замазать видом (ножницы, маркеры и ручки в подставке справа от принтера): вид идёт и там, где стекла нет в маске
PAINT = [(532, 874, 567, 919), (566, 874, 585, 992)]
_REF = None
def _ref():
    global _REF
    if _REF is None:
        import os; _REF = cv2.imread(os.path.join(os.path.dirname(__file__), '..', 'projects', 'timelapse', 'f113.png'))
    return _REF
def final(frame, quad, occ, grow=3, feather=1.0):
    g = cv2.dilate((quad > 0).astype(np.uint8), np.ones((2 * grow + 1, 2 * grow + 1), np.uint8))
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV); frame_white = ((hsv[..., 2] > 150) & (hsv[..., 1] < 70)).astype(np.uint8)
    frame_white = cv2.morphologyEx(frame_white, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    q = (quad > 0).astype(np.uint8); band = g & (1 - cv2.erode(q, np.ones((13, 13), np.uint8)))   # белую раму вычитаем только в полосе ~6 px у края
    frame_white &= band
    dark = (hsv[..., 2] < 95).astype(np.uint8) & cv2.dilate(q, np.ones((21, 21), np.uint8)); dark[870:, :] = 0   # ниже 870 край стекла закрыт предметами   # тёмная кромка стекла/уплотнитель у рамы — тоже стекло
    m = (g | dark) & (1 - frame_white) & (1 - (occ > 0).astype(np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    m[976:1012, 740:1012] = 0   # над креслом жены: вид не доходит до чёрной верхней планки спинки (её не находит ни один детектор) — иначе «бликует» по краю
    oc = (occ > 0).astype(np.uint8)
    ref = _ref(); diff = cv2.GaussianBlur(cv2.absdiff(frame, ref), (0, 0), 2).max(axis=2); same = (diff < 28).astype(np.uint8)   # подставка неподвижна: красим только пока на её месте всё как на эталоне
    for x0, y0, x1, y1 in PAINT: m[y0:y1, x0:x1] |= (1 - oc[y0:y1, x0:x1]) & same[y0:y1, x0:x1]
    return cv2.GaussianBlur(m.astype(np.float32), (0, 0), feather)[..., None]
