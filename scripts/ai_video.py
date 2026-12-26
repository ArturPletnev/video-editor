#!/usr/bin/env python3
"""Генерация видео через Alibaba Model Studio (Wan 2.7), международный регион. Ключ DASHSCOPE_API_KEY читается из .env (в git не попадает).
  ai_video.py t2v "промпт" out.mp4 [--dur 5] [--res 720P] [--ratio 9:16] [--audio]
  ai_video.py i2v "промпт" out.mp4 --image кадр.jpg [--last кадр2.jpg] [--dur 5] [--res 720P]
Платно: считается секунда выходного видео (720P ≈ $0.10/с, 1080P ≈ $0.15/с). --dry-run печатает запрос и оценку цены, ничего не отправляя.
Результат кладите в input/inbox и монтируйте как обычный клип. Ключ и ссылки результата в чат и в git не выводить."""
import argparse, base64, json, mimetypes, os, pathlib, sys, time, urllib.request
root = pathlib.Path(__file__).resolve().parent.parent
for line in (root / ".env").read_text().splitlines() if (root / ".env").exists() else []:
    if "=" in line and not line.startswith("#"): k, v = line.split("=", 1); os.environ.setdefault(k.strip(), v.strip())
KEY = os.environ.get("DASHSCOPE_API_KEY"); HOST = os.environ.get("DASHSCOPE_HOST", "https://dashscope-intl.aliyuncs.com")
ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["t2v", "i2v"]); ap.add_argument("prompt"); ap.add_argument("out")
ap.add_argument("--image"); ap.add_argument("--last"); ap.add_argument("--dur", type=int, default=5); ap.add_argument("--res", default="720P", choices=["720P", "1080P"])
ap.add_argument("--ratio", default="9:16"); ap.add_argument("--audio"); ap.add_argument("--neg", default=""); ap.add_argument("--dry-run", action="store_true"); ap.add_argument("--no-extend", action="store_true", help="не переписывать промт моделью")
ap.add_argument("--max-usd", type=float, help="Предел оценки стоимости одной задачи")
ap.add_argument("--model-t2v", default="wan2.7-t2v"); ap.add_argument("--model-i2v", default="wan2.7-i2v-2026-04-25")
a = ap.parse_args()
model = a.model_i2v if a.mode == "i2v" else a.model_t2v
happy = model == "happywan"
if happy and (a.mode != "i2v" or not 2 <= a.dur <= 45 or a.audio):
    ap.error("HappyWan: i2v 2–45 с, без звукового референса")
rates = {"720P": .10, "1080P": .20 if happy else .15}
price = round(rates[a.res] * a.dur, 6)
if a.max_usd is not None and not price <= a.max_usd:
    ap.error("Оценка превышает лимит")
data_url = lambda p: f"data:{mimetypes.guess_type(p)[0] or 'image/jpeg'};base64," + base64.b64encode(pathlib.Path(p).read_bytes()).decode()
inp = {"prompt": a.prompt}
if a.neg: inp["negative_prompt"] = a.neg
par = {"resolution": a.res, "duration": a.dur, "prompt_extend": not a.no_extend, "watermark": False}
if a.mode == "t2v":
    model = a.model_t2v; par["ratio"] = a.ratio
else:
    if not a.image: sys.exit("для i2v нужен --image")
    model = a.model_i2v; inp["media"] = [{"type": "first_frame", "url": data_url(a.image)}] + ([{"type": "last_frame", "url": data_url(a.last)}] if a.last else [])
if happy:
    par = {"resolution": a.res, "duration": a.dur, "ratio": "adaptive",
           "reference_task_type": "auto", "watermark": False, "audio": False}
    if a.neg:
        inp["prompt"] += "\nAvoid: " + inp.pop("negative_prompt")
body = {"model": model, "input": inp, "parameters": par}
show = json.loads(json.dumps(body)); [m.update(url=m["url"][:40] + "...") for m in show["input"].get("media", [])]
print(f"{a.mode} {model} {a.res} {a.dur}с ≈ ${price:.2f}"); 
if a.dry_run: print(json.dumps(show, ensure_ascii=False, indent=1)); sys.exit()
if not KEY: sys.exit("нет DASHSCOPE_API_KEY в .env")
def call(url, data=None, hdr=None):
    r = urllib.request.Request(url, data=json.dumps(data).encode() if data else None, headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json", **(hdr or {})})
    try: return json.load(urllib.request.urlopen(r, timeout=60))
    except urllib.error.HTTPError as e: sys.exit(f"HTTP {e.code}: {e.read().decode()[:300]}")
r = call(f"{HOST}/api/v1/services/aigc/video-generation/video-synthesis", body, {"X-DashScope-Async": "enable"})
tid = r["output"]["task_id"]
pathlib.Path(a.out + ".task").write_text(tid)
print("задача принята", flush=True)
t0 = time.time()
while True:
    time.sleep(15)
    result = call(f"{HOST}/api/v1/tasks/{tid}")
    o = result["output"]
    st = o["task_status"]
    print(f"  {st} {int(time.time()-t0)}с", flush=True)
    if st == "SUCCEEDED": break
    if st in ("FAILED", "CANCELED", "UNKNOWN"): sys.exit(f"{st}: {o.get('code')} {o.get('message')}")
print("usage:", {k: v for k, v in result.get("usage", {}).items() if isinstance(v, (int, float))})
out = pathlib.Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
urllib.request.urlretrieve(o["video_url"], out); print("готово:", out, f"{out.stat().st_size/1e6:.1f} МБ")
