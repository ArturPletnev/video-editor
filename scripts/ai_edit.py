#!/usr/bin/env python3
"""Правка видео через Alibaba Wan 2.7 или HappyWan. Ключ DASHSCOPE_API_KEY из .env.
  ai_edit.py in.mp4 "инструкция" out.mp4 [--res 720P|1080P] [--ref картинка.jpg ...] [--dry-run]
Вход Wan 2.7: 2–10 с, до 100 МБ. Для HappyWan: --model happywan (2–45 с, до 200 МБ).
Платно: вход + выход по тарифам Сингапура. Исходники уходят в облако только по команде владельца."""
import argparse, json, os, pathlib, subprocess, sys, time, urllib.request, urllib.parse
root = pathlib.Path(__file__).resolve().parent.parent
for line in (root / ".env").read_text().splitlines():
    if "=" in line and not line.startswith("#"): k, v = line.split("=", 1); os.environ.setdefault(k.strip(), v.strip())
HOST = os.environ.get("DASHSCOPE_HOST", "https://dashscope-intl.aliyuncs.com").rstrip("/")
rates = {"wan2.7-videoedit": {"720P": .10, "1080P": .15}, "happywan": {"720P": .10, "1080P": .20}}
ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("prompt"); ap.add_argument("out"); ap.add_argument("--res", default="720P")
ap.add_argument("--model", choices=rates, default="wan2.7-videoedit")
ap.add_argument("--max-usd", type=float, help="Предел оценки стоимости одной задачи")
ap.add_argument("--resume", help="Проверить существующую задачу без повторной отправки")
ap.add_argument("--ref", nargs="*", default=[]); ap.add_argument("--neg", default=""); ap.add_argument("--dry-run", action="store_true")
a = ap.parse_args()
MODEL = a.model
happy = MODEL == "happywan"
if a.res not in rates[MODEL]:
    ap.error("Допустимы 720P и 1080P")
dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", a.src]))
cost = round(2 * dur * rates[MODEL][a.res], 6)
print(f"{MODEL} {dur:.3f}с {a.res}: оценка ${cost:.2f} (вход+выход), референсов: {len(a.ref)}", flush=True)
if a.max_usd is not None and not cost <= a.max_usd:
    ap.error("Оценка превышает лимит")
if not 2 <= dur <= (45 if happy else 10):
    ap.error("Длительность за пределами модели")
for path in [a.src, *a.ref]:
    if not pathlib.Path(path).is_file() or not pathlib.Path(path).stat().st_size:
        ap.error("Проверьте входные файлы")
if a.dry_run: sys.exit()
KEY = os.environ["DASHSCOPE_API_KEY"]
pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
def api(url, data=None, hdr=None):
    r = urllib.request.Request(url, data=json.dumps(data).encode() if data else None, headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json", **(hdr or {})})
    try: return json.load(urllib.request.urlopen(r, timeout=60))
    except urllib.error.HTTPError as e:
        try: code = json.loads(e.read()).get("code", "APIError")
        except ValueError: code = "APIError"
        sys.exit(f"HTTP {e.code}: {code}")
def upload(path):
    p = api(f"{HOST}/api/v1/uploads?action=getPolicy&model={MODEL}")["data"]; key = f"{p['upload_dir']}/{pathlib.Path(path).name}"
    cmd = ["curl", "-s", "-S", "-o", "/dev/null", "-w", "%{http_code}", p["upload_host"], "-F", f"OSSAccessKeyId={p['oss_access_key_id']}", "-F", f"Signature={p['signature']}", "-F", f"policy={p['policy']}",
           "-F", f"x-oss-object-acl={p['x_oss_object_acl']}", "-F", f"x-oss-forbid-overwrite={p['x_oss_forbid_overwrite']}", "-F", f"key={key}", "-F", "success_action_status=200", "-F", f"file=@{path}"]
    code = subprocess.check_output(cmd).decode()
    if code != "200": sys.exit(f"загрузка не удалась: {code}")
    return f"oss://{key}"
if a.resume:
    tid = a.resume
else:
    media = [{"type": "reference_video" if happy else "video", "url": upload(a.src)}]
    media.extend({"type": "reference_image", "url": upload(r)} for r in a.ref)
    inp = {"prompt": a.prompt, "media": media}
    params = {"resolution": a.res, "watermark": False}
    if happy:
        params.update(reference_task_type="edit", ratio="adaptive", duration=-1, audio=False)
        if a.neg:
            inp["prompt"] += "\nAvoid: " + a.neg
    else:
        params.update(duration=0, audio_setting="origin", prompt_extend=True)
        if a.neg:
            inp["negative_prompt"] = a.neg
    body = {"model": MODEL, "input": inp, "parameters": params}
    r = api(f"{HOST}/api/v1/services/aigc/video-generation/video-synthesis", body, {"X-DashScope-Async": "enable", "X-DashScope-OssResourceResolve": "enable"})
    tid = r["output"]["task_id"]
    pathlib.Path(a.out + ".task").write_text(tid)
print("задача принята", flush=True)
t0 = time.time()
while True:
    time.sleep(15)
    r = api(f"{HOST}/api/v1/tasks/{tid}")
    o = r["output"]
    st = o["task_status"]
    print(f"  {st} {int(time.time()-t0)}с", flush=True)
    if st == "SUCCEEDED": break
    if st in ("FAILED", "CANCELED", "UNKNOWN"): sys.exit(f"{st}: {o.get('code')}")
print("usage:", {k: v for k, v in r.get("usage", {}).items() if isinstance(v, (int, float))})
urllib.request.urlretrieve(o["video_url"], a.out)
print("готово:", a.out)
