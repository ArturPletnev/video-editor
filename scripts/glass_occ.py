#!/usr/bin/env python3
"""Предметы перед стеклом (принтер, бумага, ножницы, голова жены, ноутбуки): точные маски по кадру.
MobileSAM по точкам на каждом предмете + уточнение края GrabCut в узкой полосе. Используется как glass_occ.occ(img) -> uint8 (1 = предмет)."""
import numpy as np, cv2
from ultralytics import SAM
_sam = None
# предметы: (имя, точки на предмете, точки-отрицания на стекле рядом)
OBJ = {
    "printer": ([(330, 930), (390, 850), (300, 975), (500, 960), (520, 870), (526, 882), (504, 858), (529, 876)], [(450, 800), (330, 800), (250, 880), (395, 880), (380, 860), (338, 880), (342, 862), (334, 896)]),
    "pens": ([(558, 906), (544, 908), (574, 934), (571, 904), (552, 960), (565, 985)], [(530, 830), (560, 850), (575, 870)]),
    "sheets": ([(285, 930), (290, 980), (314, 920), (316, 892), (318, 960)], [(330, 800), (400, 860), (338, 880), (342, 862), (300, 820)]),
    "wife": ([(850, 930), (790, 960), (900, 910), (880, 980)], [(700, 800), (760, 860), (900, 850), (650, 900)]),
    "laptop": ([(620, 1010), (760, 990)], [(650, 900), (700, 930)]),
}
def sam():
    global _sam
    if _sam is None: _sam = SAM("mobile_sam.pt")
    return _sam
def one(img, pos, neg):
    pts = [list(p) for p in pos + neg]; lab = [1] * len(pos) + [0] * len(neg)
    r = sam()(img, points=[pts], labels=[lab], verbose=False)[0]
    return r.masks.data[0].cpu().numpy().astype(np.uint8)
def refine(img, m, band=7):
    """GrabCut в полосе вокруг границы: внутри erosion — точно предмет, снаружи dilation — точно фон, между — решает GrabCut."""
    k = np.ones((2 * band + 1, 2 * band + 1), np.uint8)
    sure_fg = cv2.erode(m, k); sure_bg = 1 - cv2.dilate(m, k)
    gc = np.full(m.shape, cv2.GC_PR_BGD, np.uint8); gc[m > 0] = cv2.GC_PR_FGD; gc[sure_fg > 0] = cv2.GC_FGD; gc[sure_bg > 0] = cv2.GC_BGD
    ys, xs = np.where(cv2.dilate(m, k) > 0)
    if len(xs) == 0: return m
    x0, x1, y0, y1 = max(xs.min() - 5, 0), xs.max() + 5, max(ys.min() - 5, 0), ys.max() + 5
    sub = img[y0:y1, x0:x1].copy(); g = gc[y0:y1, x0:x1].copy(); bg = np.zeros((1, 65)); fg = np.zeros((1, 65))
    cv2.grabCut(sub, g, None, bg, fg, 4, cv2.GC_INIT_WITH_MASK)
    out = np.zeros_like(m); out[y0:y1, x0:x1] = ((g == cv2.GC_FGD) | (g == cv2.GC_PR_FGD)).astype(np.uint8); return out
ERASE = [(532, 874, 567, 919), (566, 874, 585, 992)]   # ножницы в подставке: убираем (решение Артура) — вместо них вид за окном
def occ(img, names=None, do_refine=True):
    H, W = img.shape[:2]; tot = np.zeros((H, W), np.uint8)
    for n, (pos, neg) in OBJ.items():
        if names and n not in names: continue
        m = one(img, pos, neg); m[:780, :] = 0   # предметы только в нижней зоне
        m = refine(img, m) if do_refine else m
        if n == "laptop": m = cv2.dilate(m, np.ones((5, 5), np.uint8))   # кромка ноутбука: +2 px, чтобы вид не заходил на неё (у остальных расширение даёт тёмный ободок)
        tot |= m
    for x0, y0, x1, y1 in ERASE: tot[y0:y1, x0:x1] = 0
    return tot

_yolo = None
_Q = None
def _quad():
    global _Q
    if _Q is None:
        import os; q = cv2.imread(os.path.join(os.path.dirname(__file__), '..', 'projects', 'timelapse', 'mask.png'), 0); _Q = cv2.dilate((q > 0).astype(np.uint8), np.ones((9, 9), np.uint8))
    return _Q
def hair_grow(img, seed, iters=9):
    """Тонкие/смазанные пряди (хвост, коса), которые детектор отрезает: русые пиксели (H 5–25, S 60–170, V 110–230) рядом с контуром человека в зоне окна."""
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV); h, sa, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    cand = ((h >= 9) & (h <= 17) & (sa >= 85) & (sa <= 140) & (v >= 118) & (v <= 175)).astype(np.uint8)
    cand &= cv2.dilate(_quad(), np.ones((31, 31), np.uint8)); cand[1015:, :] = 0
    cur = seed.copy(); k = np.ones((3, 3), np.uint8)
    for _ in range(iters): cur = cv2.dilate(cur, k) & (cand | seed)
    add = cv2.morphologyEx(cur, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    return add | seed
_yolo = None
def persons(img, conf=0.2, band=7):
    """Люди в кадре (YOLO-seg + GrabCut по краю): маска 1 = человек. Нужна для кадров, где головы заходят в стекло (поцелуй, финал)."""
    global _yolo
    if _yolo is None:
        from ultralytics import YOLO
        _yolo = YOLO("yolov8m-seg.pt")
    # классы: 0 — человек, 56 — стул (спинка кресла перекрывает нижний край окна)
    r = _yolo(img, classes=[0, 56], conf=conf, retina_masks=True, verbose=False)[0]; H, W = img.shape[:2]; tot = np.zeros((H, W), np.uint8)
    if r.masks is None: return tot
    cls = r.boxes.cls.cpu().numpy()
    for m, c in zip(r.masks.data.cpu().numpy(), cls):
        m = cv2.resize(m, (W, H), interpolation=cv2.INTER_NEAREST).astype(np.uint8)
        ys = np.where(m.any(axis=1))[0]
        if len(ys) == 0 or ys.max() < 1000 or m.sum() < 6000: continue
        if (m & _quad()).sum() > 0.7 * m.sum(): continue   # почти целиком внутри стекла — отражение, а не человек перед ним   # отражения в стекле целиком лежат выше стола (низ маски < 1000 px), настоящий человек уходит ниже
        m = refine(img, m, band)
        if int(c) == 56: m = cv2.dilate(m, np.ones((5, 5), np.uint8))   # спинка кресла: +2 px, чтобы вид не размывался по её верхней кромке
        tot |= m
    return hair_grow(img, tot)
