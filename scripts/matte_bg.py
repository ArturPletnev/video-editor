#!/usr/bin/env python3
"""Вырезание человека (Robust Video Matting, onnxruntime, CPU).
usage: matte_bg.py <вход 1080x1920.mp4> <папка_вывода> [--ratio 0.5]
Пишет в папку: alpha.mkv (маска, ffv1) и fgr.mkv (цвет человека без фона на границе, ffv1).
Чистка: мелкие обрывки вне основной фигуры убираются, полупрозрачная кайма стягивается (lo/hi), без эрозии лица.
Модель: assets/models/rvm_mobilenetv3_fp32.onnx (в .gitignore; релиз PeterL1n/RobustVideoMatting v1.0.0)."""
import subprocess, sys, pathlib, numpy as np, cv2, onnxruntime as ort
root = pathlib.Path(__file__).resolve().parent.parent
src, out = sys.argv[1], pathlib.Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
arg = lambda k, d: float(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d
ratio, LO, HI, MINA = arg("--ratio", 0.5), arg("--lo", 0.12), arg("--hi", 0.88), arg("--minarea", 6000)
W, H = 1080, 1920
sess = ort.InferenceSession(str(root / "assets/models/rvm_mobilenetv3_fp32.onnx"), providers=["CPUExecutionProvider"])
rd = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-vf", f"scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
fps = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate", "-of", "csv=p=0", src]).decode().strip()
enc = lambda pix, name: subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", pix, "-s", f"{W}x{H}", "-r", fps, "-i", "-", "-c:v", "ffv1", str(out / name)], stdin=subprocess.PIPE)
wa, wf = enc("gray", "alpha.mkv"), enc("rgb24", "fgr.mkv")
rec = [np.zeros((1, 1, 1, 1), np.float32) for _ in range(4)]; dr = np.array([ratio], np.float32); n = 0
while True:
    buf = rd.stdout.read(W * H * 3)
    if len(buf) < W * H * 3: break
    x = (np.frombuffer(buf, np.uint8).reshape(H, W, 3).astype(np.float32) / 255).transpose(2, 0, 1)[None]
    fgr, pha, *rec = sess.run(None, dict(src=x, r1i=rec[0], r2i=rec[1], r3i=rec[2], r4i=rec[3], downsample_ratio=dr))
    a = np.clip(pha[0, 0], 0, 1)
    # убрать обрывки: оставляем компоненты связности крупнее MINA, остальное зануляем
    m = (a > 0.5).astype(np.uint8); k, lab, st, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
    keep = np.zeros(k, bool); keep[1:] = st[1:, cv2.CC_STAT_AREA] >= MINA
    near = cv2.dilate(keep[lab].astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))).astype(bool)
    a = np.where(near, a, 0.0)
    a = np.clip((a - LO) / (HI - LO), 0, 1); a = a * a * (3 - 2 * a)      # стянуть кайму (smoothstep)
    a = cv2.GaussianBlur(a, (0, 0), 0.8)
    wa.stdin.write((a * 255).astype(np.uint8).tobytes())
    wf.stdin.write((np.clip(fgr[0].transpose(1, 2, 0), 0, 1) * 255).astype(np.uint8).tobytes()); n += 1
    if n % 30 == 0: print(n, "кадров", flush=True)
for w in (wa, wf): w.stdin.close(); w.wait()
print("готово", n)
