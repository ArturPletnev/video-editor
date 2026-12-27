#!/usr/bin/env python3
"""Выгрузка статистики своего канала YouTube (только чтение) в projects/yt/videos.json (не в git).
usage: yt_fetch.py [--days 365]"""
import argparse, datetime, json, pathlib
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
R = pathlib.Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser(); ap.add_argument("--days", type=int, default=365); a = ap.parse_args()
cr = Credentials.from_authorized_user_file(R / ".secrets/youtube_token.json")
yt = build("youtube", "v3", credentials=cr); ya = build("youtubeAnalytics", "v2", credentials=cr)
ch = yt.channels().list(part="snippet,statistics,contentDetails", mine=True).execute()["items"][0]
up = ch["contentDetails"]["relatedPlaylists"]["uploads"]
ids, tok = [], None
while True:
    r = yt.playlistItems().list(part="contentDetails", playlistId=up, maxResults=50, pageToken=tok).execute()
    ids += [i["contentDetails"]["videoId"] for i in r["items"]]; tok = r.get("nextPageToken")
    if not tok: break
vids = {}
for i in range(0, len(ids), 50):
    for v in yt.videos().list(part="snippet,statistics,contentDetails", id=",".join(ids[i:i+50])).execute()["items"]:
        vids[v["id"]] = dict(title=v["snippet"]["title"], published=v["snippet"]["publishedAt"], duration=v["contentDetails"]["duration"],
                             views=int(v["statistics"].get("viewCount", 0)), likes=int(v["statistics"].get("likeCount", 0)),
                             comments=int(v["statistics"].get("commentCount", 0)))
end = datetime.date.today(); start = end - datetime.timedelta(days=a.days)
try:
    rep = ya.reports().query(ids="channel==MINE", startDate=str(start), endDate=str(end), dimensions="video",
        metrics="views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained", sort="-views", maxResults=200).execute()
    cols = [c["name"] for c in rep["columnHeaders"]]
    for row in rep.get("rows", []):
        d = dict(zip(cols, row))
        if d["video"] in vids: vids[d["video"]]["analytics"] = {k: v for k, v in d.items() if k != "video"}
    err = None
except Exception as e:
    err = str(e)[:300]
out = R / "projects/yt"; out.mkdir(parents=True, exist_ok=True)
(out / "videos.json").write_text(json.dumps(dict(channel=ch["snippet"]["title"], subscribers=ch["statistics"].get("subscriberCount"),
    videos=vids, analytics_error=err), ensure_ascii=False, indent=1))
print("канал:", ch["snippet"]["title"], "| подписчиков:", ch["statistics"].get("subscriberCount"), "| роликов:", len(vids), "| аналитика:", "ошибка " + err if err else "ок")
