#!/usr/bin/env python3
"""Seedance (BytePlus ModelArk): фото→видео и текст→видео.
  seedance.py i2v --image фото.jpg --prompt "..." [--res 720p] [--dur 5] [--ratio 9:16] [--out out.mp4]   — по умолчанию dry-run
  добавить --run для реального запуска (бесплатная квота тратится первой, дальше платно!).
Ключ: BYTEPLUS_API_KEY в .env (не печатается). Токены ≈ w*h*fps*сек/1024 (оценка)."""
import argparse, base64, json, os, pathlib, sys, time, urllib.request
ROOT = pathlib.Path(__file__).resolve().parent.parent
for l in (ROOT / ".env").read_text().splitlines():
    if l.startswith("BYTEPLUS_API_KEY="): os.environ["BYTEPLUS_API_KEY"] = l.split("=", 1)[1].strip()
API = "https://ark.ap-southeast.bytepluses.com/api/v3/contents/generations/tasks"
SIZES = {"480p": (854, 480), "720p": (1280, 720), "1080p": (1920, 1080)}
a = argparse.ArgumentParser(); a.add_argument("mode", choices=["i2v", "t2v"]); a.add_argument("--image"); a.add_argument("--prompt", required=True)
a.add_argument("--model", default="seedance-1-0-pro-250528"); a.add_argument("--res", default="720p"); a.add_argument("--dur", type=int, default=5)
a.add_argument("--ratio", default="9:16"); a.add_argument("--out", default="output/seedance.mp4"); a.add_argument("--run", action="store_true"); a.add_argument("--negative", default="")
a = a.parse_args()
w, h = SIZES[a.res]; tok = w * h * 24 * a.dur / 1024
text = f"{a.prompt} --resolution {a.res} --duration {a.dur} --ratio {a.ratio} --camerafixed true"
content = [{"type": "text", "text": text}]
if a.mode == "i2v":
    if not a.image: sys.exit("нужен --image")
    d = pathlib.Path(a.image).read_bytes(); mime = "image/png" if a.image.lower().endswith("png") else "image/jpeg"
    content.append({"type": "image_url", "image_url": {"url": f"data:{mime};base64,{base64.b64encode(d).decode()}"}})
body = {"model": a.model, "content": content}
print(f"модель {a.model}, {a.res}, {a.dur} с, ≈{tok/1000:.0f}K токенов (из бесплатных 2 000K; оценка), режим {'ЗАПУСК' if a.run else 'dry-run'}\nпромт: {text}")
if not a.run: sys.exit(0)
H = {"Authorization": f"Bearer {os.environ['BYTEPLUS_API_KEY']}", "Content-Type": "application/json"}
def call(url, data=None):
    r = urllib.request.Request(url, data=json.dumps(data).encode() if data else None, headers=H)
    try: return json.load(urllib.request.urlopen(r, timeout=60))
    except urllib.error.HTTPError as e: sys.exit(f"HTTP {e.code}: {e.read().decode()[:400]}")
tid = call(API, body)["id"]; print("задача", tid)
while True:
    r = call(f"{API}/{tid}"); s = r.get("status"); print(s, flush=True)
    if s == "succeeded": break
    if s in ("failed", "cancelled"): sys.exit(json.dumps(r)[:500])
    time.sleep(10)
url = r["content"]["video_url"]; out = ROOT / a.out; out.parent.mkdir(exist_ok=True)
urllib.request.urlretrieve(url, out); print("готово", out, json.dumps(r.get("usage", {})))
