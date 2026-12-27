#!/usr/bin/env python3
"""Глубокая выгрузка YouTube Analytics по роликам из projects/yt/table.json (только чтение, в git не кладём результат):
кривая удержания, источники трафика, просмотры по дням. Результат: projects/yt/deep.json"""
import json, pathlib, datetime
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
R = pathlib.Path(__file__).resolve().parent.parent
cr = Credentials.from_authorized_user_file(R / ".secrets/youtube_token.json")
ya = build("youtubeAnalytics", "v2", credentials=cr)
rows = [r for r in json.load(open(R / "projects/yt/table.json")) if r["date"] >= "2026-06-01"]
end = str(datetime.date.today()); out = {}
def q(**k):
    try: return ya.reports().query(ids="channel==MINE", endDate=end, **k).execute()
    except Exception as e: return {"error": str(e)[:200]}
for r in rows:
    i = r["id"]; s = r["date"]
    ret = q(startDate=s, dimensions="elapsedVideoTimeRatio", filters=f"video=={i}", metrics="audienceWatchRatio,relativeRetentionPerformance")
    src = q(startDate=s, dimensions="insightTrafficSourceType", filters=f"video=={i}", metrics="views,estimatedMinutesWatched")
    day = q(startDate=s, dimensions="day", filters=f"video=={i}", metrics="views", sort="day")
    out[i] = dict(retention=ret.get("rows"), sources=src.get("rows"), daily=day.get("rows"), err=[x["error"] for x in (ret, src, day) if "error" in x])
    print(i, len(out[i]["retention"] or []), out[i]["err"][:1], flush=True)
json.dump(out, open(R / "projects/yt/deep.json", "w"), ensure_ascii=False)
