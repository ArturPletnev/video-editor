#!/usr/bin/env python3
"""Входящие исходники из общей папки Яндекс Диска (video-in): inbox.py [--get] [--all]
Без аргументов показывает, что нового с прошлой проверки. --get скачивает новые в input/inbox/. --all показывает всё.
Ссылка берётся из VIDEO_IN_URL (env или .env в корне проекта; .env не в git: репозиторий публичный).
Состояние (что уже видели) хранится в projects/.inbox_seen.json (не в git)."""
import json, os, pathlib, subprocess, sys
root = pathlib.Path(__file__).resolve().parent.parent
url = os.environ.get("VIDEO_IN_URL")
if not url and (root / ".env").exists():
    for l in (root / ".env").read_text().splitlines():
        if l.startswith("VIDEO_IN_URL="): url = l.split("=", 1)[1].strip()
if not url: sys.exit("Нет VIDEO_IN_URL (env или .env)")
import urllib.parse, urllib.request
API = "https://cloud-api.yandex.net/v1/disk/public/resources"
def items(path=""):
    q = urllib.parse.urlencode({"public_key": url, "path": path, "limit": 500, "sort": "-modified"})
    with urllib.request.urlopen(f"{API}?{q}", timeout=60) as r: d = json.load(r)
    if d["type"] == "file": yield d, d["name"]; return
    for e in d["_embedded"]["items"]:
        p = f"{path}/{e['name']}"
        if e["type"] == "dir": yield from items(p)
        else: yield e, p.lstrip("/")
state_f = root / "projects/.inbox_seen.json"; state_f.parent.mkdir(exist_ok=True)
seen = json.load(open(state_f)) if state_f.exists() else {}
files = list(items()); new = []
for e, rel in files:
    key = f"{rel}|{e.get('size')}|{e.get('modified')}"
    is_new = seen.get(rel) != key
    if is_new or "--all" in sys.argv: print(f"{'НОВЫЙ ' if is_new else '      '}{e.get('size',0)/1e6:8.1f} МБ  {e.get('modified','')[:16]}  {rel}")
    if is_new: new.append((e, rel, key))
if not new: print("новых файлов нет")
if "--get" in sys.argv and new:
    dest = root / "input/inbox"; dest.mkdir(parents=True, exist_ok=True)
    for e, rel, key in new:
        out = dest / rel; out.parent.mkdir(parents=True, exist_ok=True)
        href = json.load(urllib.request.urlopen(f"{API}/download?" + urllib.parse.urlencode({"public_key": url, "path": e["path"]}), timeout=60))["href"]
        urllib.request.urlretrieve(href, str(out) + ".part"); os.replace(str(out) + ".part", out); seen[rel] = key; print("скачано:", out)
    json.dump(seen, open(state_f, "w"), ensure_ascii=False)
