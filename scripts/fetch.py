#!/usr/bin/env python3
"""Скачать публичную папку/файл Яндекс Диска.
usage: fetch.py <ссылка> <папка> [--list]   (токен не нужен)"""
import sys, os, json, urllib.parse, urllib.request
API = "https://cloud-api.yandex.net/v1/disk/public/resources"
def get(url):
    with urllib.request.urlopen(url, timeout=60) as r: return json.load(r)
def items(link, path="", limit=200):
    q = urllib.parse.urlencode({"public_key": link, "path": path, "limit": limit})
    d = get(f"{API}?{q}")
    if d["type"] == "file": yield d, d["name"]; return
    for e in d["_embedded"]["items"]:
        p = f"{path}/{e['name']}"
        if e["type"] == "dir": yield from items(link, p, limit)
        else: yield e, p.lstrip("/")
def main():
    link, dest = sys.argv[1], sys.argv[2]; only_list = "--list" in sys.argv
    for e, rel in items(link, ""):
        size = e.get("size", 0) / 1e6
        print(f"{size:8.1f} MB  {e.get('mime_type','?'):16}  {rel}")
        if only_list: continue
        out = os.path.join(dest, rel)
        if os.path.exists(out) and os.path.getsize(out) == e.get("size"): continue
        os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
        q = urllib.parse.urlencode({"public_key": link, "path": e["path"]})
        href = get(f"{API}/download?{q}")["href"]
        urllib.request.urlretrieve(href, out + ".part"); os.replace(out + ".part", out)
main()
