#!/usr/bin/env python3
"""Правка видео по инструкции через Alibaba Wan 2.7 (wan2.7-videoedit). Ключ DASHSCOPE_API_KEY из .env.
  ai_edit.py in.mp4 "инструкция" out.mp4 [--res 720P|1080P] [--ref картинка.jpg ...] [--dry-run]
Вход 2–10 с, mp4/mov, до 100 МБ. Файл заливается во временное хранилище Alibaba (хранится ~48 ч) и по задаче обрабатывается там.
Платно: считается вход + выход в секундах (цена в документации не найдена, оценка по ставке генерации). Люди и личные интерьеры уходят в облако: делать только по команде владельца."""
import argparse, json, os, pathlib, subprocess, sys, time, urllib.request, urllib.parse
root = pathlib.Path(__file__).resolve().parent.parent
for line in (root / ".env").read_text().splitlines():
    if "=" in line and not line.startswith("#"): k, v = line.split("=", 1); os.environ.setdefault(k.strip(), v.strip())
KEY = os.environ["DASHSCOPE_API_KEY"]; HOST = os.environ.get("DASHSCOPE_HOST", "https://dashscope-intl.aliyuncs.com"); MODEL = "wan2.7-videoedit"
ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("prompt"); ap.add_argument("out"); ap.add_argument("--res", default="720P")
ap.add_argument("--ref", nargs="*", default=[]); ap.add_argument("--neg", default=""); ap.add_argument("--dry-run", action="store_true")
a = ap.parse_args()
dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", a.src]))
print(f"{a.src} {dur:.1f}с {a.res}: оценка ${2 * dur * {'720P': .10, '1080P': .15}[a.res]:.2f} (вход+выход)")
if a.dry_run: sys.exit()
def api(url, data=None, hdr=None):
    r = urllib.request.Request(url, data=json.dumps(data).encode() if data else None, headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json", **(hdr or {})})
    try: return json.load(urllib.request.urlopen(r, timeout=60))
    except urllib.error.HTTPError as e: sys.exit(f"HTTP {e.code}: {e.read().decode()[:400]}")
def upload(path):
    p = api(f"{HOST}/api/v1/uploads?action=getPolicy&model={MODEL}")["data"]; key = f"{p['upload_dir']}/{pathlib.Path(path).name}"
    cmd = ["curl", "-s", "-S", "-o", "/dev/null", "-w", "%{http_code}", p["upload_host"], "-F", f"OSSAccessKeyId={p['oss_access_key_id']}", "-F", f"Signature={p['signature']}", "-F", f"policy={p['policy']}",
           "-F", f"x-oss-object-acl={p['x_oss_object_acl']}", "-F", f"x-oss-forbid-overwrite={p['x_oss_forbid_overwrite']}", "-F", f"key={key}", "-F", "success_action_status=200", "-F", f"file=@{path}"]
    code = subprocess.check_output(cmd).decode()
    if code != "200": sys.exit(f"загрузка не удалась: {code}")
    return f"oss://{key}"
media = [{"type": "video", "url": upload(a.src)}] + [{"type": "reference_image", "url": upload(r)} for r in a.ref]
inp = {"prompt": a.prompt, "media": media}; 
if a.neg: inp["negative_prompt"] = a.neg
body = {"model": MODEL, "input": inp, "parameters": {"resolution": a.res, "duration": 0, "audio_setting": "origin", "prompt_extend": True, "watermark": False}}
r = api(f"{HOST}/api/v1/services/aigc/video-generation/video-synthesis", body, {"X-DashScope-Async": "enable", "X-DashScope-OssResourceResolve": "enable"})
tid = r["output"]["task_id"]; print("задача", tid); t0 = time.time()
while True:
    time.sleep(15); o = api(f"{HOST}/api/v1/tasks/{tid}")["output"]; st = o["task_status"]; print(f"  {st} {int(time.time()-t0)}с", flush=True)
    if st == "SUCCEEDED": break
    if st in ("FAILED", "CANCELED", "UNKNOWN"): sys.exit(f"{st}: {o.get('code')} {o.get('message')}")
pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True); urllib.request.urlretrieve(o["video_url"], a.out); print("готово:", a.out)
