#!/usr/bin/env python3
"""Ролик «окно с временами года» (~30 с): render_story.py выход_без_звука.mp4
Склейка из исходника (штатив) по плану SH; окно по маске стекла (mask.png) заменяется «плёнкой»: рассвет → лето → осень → зима → закат → луна → новогодняя ёлка.
Маски предметов перед стеклом: статика (occ_static.npy) + голова жены (wife_keys.npz) в сцене s3, люди (keys_*.npz) в сценах поцелуя и финала; между ключами — оптический поток."""
import sys, subprocess, numpy as np, cv2
sys.path.insert(0, __file__.rsplit("/", 1)[0]); import glass_final, season_comp
B = "projects/timelapse/"; TR = B + "tr/"; SRC = "input/inbox/20261216_182126.mp4"; OUT = sys.argv[1]
FPS = 30; W, H = 1080, 1920
# сцены: (имя, начало в исходнике, длительность, режим). Склейки на битах трека (≈91 BPM).
SH = [("s1", 100.0, 3.15, None), ("s2", 109.5, 3.29, None), ("s3", 113.5, 9.23, "wife"), ("s4", 56.0, 5.27, "kiss"), ("s5", 63.5, 9.06, "final")]
T_DISS, RAMP = 6.64, 0.5                    # момент пальца (исходник 113,7 с) и растворение реального окна в предрассвет
CLIPS = ["predawn_dawn", "dawn_summer", "summer_autumn", "autumn_winter", "winter_sunset", "sunset_moon", "moon_newyear"]; T_CLIP0 = T_DISS + RAMP
T_HOLD = T_CLIP0 + 2 * len(CLIPS)
quad = cv2.imread(B + "mask.png", 0); static = np.load(B + "occ_static.npy")
ys, xs = np.where(quad > 0); BX0, BY0, BX1, BY1 = xs.min() - season_comp.PAD, ys.min() - season_comp.PAD, xs.max() + 1 + season_comp.PAD, ys.max() + 1 + 40; BW, BH = BX1 - BX0, BY1 - BY0
def load(path):
    c = cv2.VideoCapture(path); fr = []
    while True:
        ok, f = c.read()
        if not ok: break
        fr.append(cv2.resize(f, (BW, BH), interpolation=cv2.INTER_AREA))
    return fr
film = [load(TR + c + ".mp4") for c in CLIPS]; hold = load(TR + "newyear_hold.mp4")
hold = hold + hold[::-1][1:-1]            # туда-обратно
def win_frame(t):
    if t < T_CLIP0: return film[0][0]
    if t < T_HOLD:
        i = int((t - T_CLIP0) // 2); j = min(int(round((t - T_CLIP0 - 2 * i) * FPS)), len(film[i]) - 1); return film[i][j]
    return hold[int(round((t - T_HOLD) * FPS)) % len(hold)]
def paste(frame, small):
    pl = np.zeros_like(frame); X0, Y0, X1, Y1 = max(BX0, 0), max(BY0, 0), min(BX1, W), min(BY1, H); pl[Y0:Y1, X0:X1] = small[Y0 - BY0:Y1 - BY0, X0 - BX0:X1 - BX0]; return pl
# ключи: жена (s3)
wk = np.load(B + "wife_keys.npz", allow_pickle=True); WK_M = wk["wife"]; WK_G = [cv2.resize(cv2.imread(f, 0), None, fx=.5, fy=.5) for f in wk["files"]]; WK_T = 113.0 + 0.5 * np.arange(len(WK_M))
def load_keys(p):
    d = np.load(p); h, w = [int(v) for v in d["shape"]]; return d["t"], [np.unpackbits(m)[:h * w].reshape(h, w).astype(np.uint8) for m in d["m"]], list(d["g"])
KEYS = {"kiss": load_keys(B + "keys_kiss.npz"), "final": load_keys(B + "keys_s5.npz"), "wife": load_keys(B + "keys_s3.npz")}
def warp(mask, gcur, gkey):
    """маска ключевого кадра → текущий кадр по оптическому потоку (считаем на 1/2, применяем на полном)"""
    flow = cv2.calcOpticalFlowFarneback(gcur, gkey, None, 0.5, 3, 25, 3, 5, 1.1, 0); flow = cv2.resize(flow, (W, H)) * 2
    gx, gy = np.meshgrid(np.arange(W), np.arange(H)); return (cv2.remap(mask.astype(np.float32), (gx + flow[..., 0]).astype(np.float32), (gy + flow[..., 1]).astype(np.float32), cv2.INTER_LINEAR) > 0.5).astype(np.uint8)
def occ_for(mode, ts, fr, g):
    kt, km, kg = KEYS[mode]; k = int(np.argmin(np.abs(kt - ts))); o = static | cv2.dilate(warp(km[k], g, kg[k]) | km[k], np.ones((3, 3), np.uint8))   # плюс маска ключа без сдвига: страховка, когда поток на однотонном «уплывает»
    return o
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "14", "-pix_fmt", "yuv420p", "-profile:v", "high", OUT], stdin=subprocess.PIPE)
O = 0.0; n_out = 0
for name, s0, dur, mode in SH:
    cap = cv2.VideoCapture(SRC); cap.set(cv2.CAP_PROP_POS_MSEC, s0 * 1000); n = int(round(dur * FPS))
    for i in range(n):
        ok, fr = cap.read()
        if not ok: break
        t = O + i / FPS; ts = s0 + i / FPS
        if mode and t >= T_DISS:
            m = float(np.clip((t - T_DISS) / RAMP, 0, 1)); g = cv2.resize(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY), None, fx=.5, fy=.5)
            a = glass_final.final(fr, quad, occ_for(mode, ts, fr, g)) * m; fr = season_comp.comp(fr, a, paste(fr, win_frame(t)))
        enc.stdin.write(fr.tobytes()); n_out += 1
        if n_out % 60 == 0: print(f"{n_out} кадров, O={t:.1f} с", flush=True)
    O += dur
enc.stdin.close(); enc.wait(); print("ГОТОВО", n_out, "кадров")
