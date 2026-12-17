#!/usr/bin/env python3
"""Сезонное окно по кадрам: render_window.py исходник.mp4 t0 t1 выход_dir [--plates summer,autumn,winter,spring] [--test]
Маска стекла: quad (mask.png) + статичные предметы (occ_static.npy) + голова жены (ключи wife_keys.npz каждые 0.5 с, между ключами — Farneback).
Вид: статичные плиты (тест) либо видеоплита --plate-video. Пишет PNG кадров окна всего кадра (1080x1920) в выход_dir."""
import sys, argparse, numpy as np, cv2, pathlib
sys.path.insert(0, __file__.rsplit("/", 1)[0]); import glass_final, season_comp
ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("t0", type=float); ap.add_argument("t1", type=float); ap.add_argument("out")
ap.add_argument("--base", default="projects/timelapse"); ap.add_argument("--key-t0", type=float, default=113.0); ap.add_argument("--key-step", type=float, default=0.5)
ap.add_argument("--plates", default="summer,autumn,winter,spring"); ap.add_argument("--fps", type=float, default=30); a = ap.parse_args()
B = pathlib.Path(a.base); out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
quad = cv2.imread(str(B / "mask.png"), 0); static = np.load(B / "occ_static.npy"); keys = np.load(B / "wife_keys.npz", allow_pickle=True)["wife"]
K = [cv2.imread(f, 0) for f in np.load(B / "wife_keys.npz", allow_pickle=True)["files"]]
names = a.plates.split(","); plates = {n: cv2.imread(str(B / f"plate_{n}.png")) for n in names}
cap = cv2.VideoCapture(a.src); cap.set(cv2.CAP_PROP_POS_MSEC, a.t0 * 1000); ROI = (slice(740, 1110), slice(380, 1080))
n = int(round((a.t1 - a.t0) * a.fps)); seg = (a.t1 - a.t0) / len(names)
for i in range(n):
    ok, fr = cap.read()
    if not ok: break
    t = a.t0 + i / a.fps; k = int(np.clip(round((t - a.key_t0) / a.key_step), 0, len(K) - 1))
    g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY); wf = np.zeros(fr.shape[:2], np.uint8)
    flow = cv2.calcOpticalFlowFarneback(g[ROI], K[k][ROI], None, 0.5, 3, 25, 3, 5, 1.1, 0)   # текущий → ключевой
    h, w = flow.shape[:2]; gx, gy = np.meshgrid(np.arange(w), np.arange(h)); mk = keys[k][ROI].astype(np.float32)
    wf[ROI] = (cv2.remap(mk, (gx + flow[..., 0]).astype(np.float32), (gy + flow[..., 1]).astype(np.float32), cv2.INTER_LINEAR) > 0.5).astype(np.uint8)
    al = glass_final.final(fr, quad, static | wf)
    p = plates[names[min(int((t - a.t0) / seg), len(names) - 1)]]
    cv2.imwrite(str(out / f"w_{i:04d}.png"), season_comp.comp(fr, al, season_comp.plate_for(fr, quad, p)))
print("кадров", n)
