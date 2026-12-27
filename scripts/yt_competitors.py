#!/usr/bin/env python3
"""Поиск Shorts конкурентов по темам и их публичная статистика (YouTube Data API, чтение).
usage: yt_competitors.py "запрос" ["запрос" ...] [--after 2026-06-01]. Результат: projects/yt/comp.json (не в git)."""
import argparse, json, pathlib, re
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
R = pathlib.Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser(); ap.add_argument("q", nargs="+"); ap.add_argument("--after", default="2026-06-01"); ap.add_argument("--n", type=int, default=25)
a = ap.parse_args()
yt = build("youtube", "v3", credentials=Credentials.from_authorized_user_file(R / ".secrets/youtube_token.json"))
def sec(s):
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", s); h, mi, se = [int(x or 0) for x in m.groups()]; return h*3600+mi*60+se
found = {}
for q in a.q:
    r = yt.search().list(part="id", q=q, type="video", videoDuration="short", order="viewCount", publishedAfter=a.after + "T00:00:00Z", maxResults=a.n).execute()
    for it in r["items"]: found.setdefault(it["id"]["videoId"], q)
ids = list(found); vids = {}
for i in range(0, len(ids), 50):
    for v in yt.videos().list(part="snippet,statistics,contentDetails", id=",".join(ids[i:i+50])).execute()["items"]:
        if sec(v["contentDetails"]["duration"]) <= 60:
            vids[v["id"]] = dict(q=found[v["id"]], title=v["snippet"]["title"], channel=v["snippet"]["channelTitle"], cid=v["snippet"]["channelId"],
                published=v["snippet"]["publishedAt"][:10], dur=sec(v["contentDetails"]["duration"]), views=int(v["statistics"].get("viewCount", 0)),
                likes=int(v["statistics"].get("likeCount", 0)), comments=int(v["statistics"].get("commentCount", 0)), tags=v["snippet"].get("tags", [])[:8])
cids = list({v["cid"] for v in vids.values()}); subs = {}
for i in range(0, len(cids), 50):
    for c in yt.channels().list(part="statistics", id=",".join(cids[i:i+50])).execute()["items"]:
        subs[c["id"]] = int(c["statistics"].get("subscriberCount", 0)) if not c["statistics"].get("hiddenSubscriberCount") else None
for v in vids.values(): v["subs"] = subs.get(v["cid"])
p = R / "projects/yt/comp.json"; old = json.load(open(p)) if p.exists() else {}
old.update(vids); p.write_text(json.dumps(old, ensure_ascii=False, indent=1)); print("найдено:", len(vids), "| всего в базе:", len(old))
