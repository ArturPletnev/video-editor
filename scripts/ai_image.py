#!/usr/bin/env python3
"""Картинки через Alibaba Model Studio (wan2.7-image, международный регион). Ключ DASHSCOPE_API_KEY из .env.
  ai_image.py "промпт" out.png [--ref кадр.png ...] [--size 1024*1024] [--dry-run]
С --ref редактирует/продолжает картинку (тот же план, другой сезон). Цена ≈ $0.03 за картинку (по прайсу Alibaba, проверять в консоли)."""
import argparse, base64, json, mimetypes, os, pathlib, sys, urllib.request
root = pathlib.Path(__file__).resolve().parent.parent
for line in (root / ".env").read_text().splitlines() if (root / ".env").exists() else []:
    if "=" in line and not line.startswith("#"): k, v = line.split("=", 1); os.environ.setdefault(k.strip(), v.strip())
KEY = os.environ.get("DASHSCOPE_API_KEY"); HOST = os.environ.get("DASHSCOPE_HOST", "https://dashscope-intl.aliyuncs.com")
ap = argparse.ArgumentParser(); ap.add_argument("prompt"); ap.add_argument("out"); ap.add_argument("--ref", nargs="*", default=[]); ap.add_argument("--size", default="1024*1024")
ap.add_argument("--model", default="wan2.7-image"); ap.add_argument("--dry-run", action="store_true"); a = ap.parse_args()
print(f"{a.model} {a.size}: оценка ≈ $0.03")
if a.dry_run: sys.exit()
du = lambda p: f"data:{mimetypes.guess_type(p)[0] or 'image/png'};base64," + base64.b64encode(pathlib.Path(p).read_bytes()).decode()
content = [{"image": du(r)} for r in a.ref] + [{"text": a.prompt}]
body = {"model": a.model, "input": {"messages": [{"role": "user", "content": content}]}, "parameters": {"size": a.size, "n": 1, "watermark": False}}
req = urllib.request.Request(f"{HOST}/api/v1/services/aigc/multimodal-generation/generation", data=json.dumps(body).encode(), headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"})
try: r = json.load(urllib.request.urlopen(req, timeout=300))
except urllib.error.HTTPError as e: sys.exit(f"HTTP {e.code}: {e.read().decode()[:500]}")
url = r["output"]["choices"][0]["message"]["content"][0]["image"]
pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True); urllib.request.urlretrieve(url, a.out); print("готово:", a.out)
