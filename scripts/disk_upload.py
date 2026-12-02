#!/usr/bin/env python3
"""Загрузка файла в папку приложения на Яндекс Диске и публичная ссылка.
usage: disk_upload.py <файл> [--name имя.mp4] [--no-link]
Токен: переменная YANDEX_DISK_TOKEN (или файл .env в корне проекта). Права: cloud_api:disk.app_folder."""
import argparse, json, os, pathlib, sys, time, urllib.parse, urllib.request, urllib.error

API = "https://cloud-api.yandex.net/v1/disk"

def token():
    """Токен: YANDEX_DISK_TOKEN из окружения, затем из .env проекта или из файла в YANDEX_ENV_FILE
    (там допустим и YANDEX_OAUTH_TOKEN). Значение нигде не печатается."""
    t = os.environ.get("YANDEX_DISK_TOKEN")
    files = [pathlib.Path(__file__).resolve().parent.parent / ".env"]
    if os.environ.get("YANDEX_ENV_FILE"): files.insert(0, pathlib.Path(os.environ["YANDEX_ENV_FILE"]).expanduser())
    for env in files:
        if t or not env.exists(): continue
        for line in env.read_text().splitlines():
            k, _, v = line.partition("=")
            if k in ("YANDEX_DISK_TOKEN", "YANDEX_OAUTH_TOKEN") and v.strip(): t = v.strip().strip('"\''); break
    if not t: sys.exit("Нет токена: YANDEX_DISK_TOKEN в env/.env или YANDEX_ENV_FILE")
    return t

def call(method, url, tok, data=None):
    req = urllib.request.Request(url, method=method, data=data, headers={"Authorization": f"OAuth {tok}"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            body = r.read(); return r.status, (json.loads(body) if body else {})
    except urllib.error.HTTPError as e:
        sys.exit(f"HTTP {e.code} {method} {url.split('?')[0]}: {e.read()[:300].decode('utf-8','replace')}")

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("file"); ap.add_argument("--name"); ap.add_argument("--dir", default="video-editor"); ap.add_argument("--no-link", action="store_true")
    a = ap.parse_args(); tok = token()
    src = pathlib.Path(a.file); name = a.name or src.name
    path = f"app:/{a.dir}/{name}" if a.dir else f"app:/{name}"
    _, up = call("GET", f"{API}/resources/upload?" + urllib.parse.urlencode({"path": path, "overwrite": "true"}), tok)
    with open(src, "rb") as f:                      # потоковая заливка, файл целиком в память не читаем
        req = urllib.request.Request(up["href"], method="PUT", data=f, headers={"Content-Length": str(src.stat().st_size)})
        urllib.request.urlopen(req, timeout=1800).read()
    print(f"загружено: {path} ({src.stat().st_size/1e6:.1f} МБ)")
    if a.no_link: return
    for i in range(4):                               # publish иногда отдаёт 500 сразу после загрузки — повторяем
        try:
            call("PUT", f"{API}/resources/publish?" + urllib.parse.urlencode({"path": path}), tok); break
        except SystemExit:
            if i == 3: raise
            time.sleep(8)
    for _ in range(5):
        _, meta = call("GET", f"{API}/resources?" + urllib.parse.urlencode({"path": path, "fields": "public_url"}), tok)
        if meta.get("public_url"): print("ссылка:", meta["public_url"]); return
        time.sleep(1)
    print("ссылка не получена (файл загружен)")
main()
