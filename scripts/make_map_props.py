#!/usr/bin/env python3
"""Пропсы анимации маршрута RouteMap: make_map_props.py -> projects/fermamap/map_props.json
Мировые координаты = пиксели карты z13 (map13.png). Слой z16 (map16.png) кладётся в те же координаты с масштабом 1/8."""
import json, math, pathlib
root = pathlib.Path(__file__).resolve().parent.parent; d = root / "projects/fermamap"
m13 = json.load(open(d / "map13.json")); m16 = json.load(open(d / "map16.json"))
def w13(lon, lat):
    n = 2 ** 13; x = (lon + 180) / 360 * n; y = (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n; return [(x - m13["x0"]) * 256, (y - m13["y0"]) * 256]
r = json.load(open(d / "route.json"))["routes"][0]["geometry"]["coordinates"]
route = [w13(*p) for p in r]
# прореживаем (оставляем точки не ближе 1.5 px)
pts = [route[0]]
for p in route[1:]:
    if math.hypot(p[0] - pts[-1][0], p[1] - pts[-1][1]) > 1.5: pts.append(p)
pts.append(route[-1])
props = {"durationSec": 5.0, "route": [[round(x, 1), round(y, 1)] for x, y in pts], "map13": {"w": m13["w"], "h": m13["h"]},
         "map16": {"ox": (m16["x0"] * 256) / 8 - m13["x0"] * 256, "oy": (m16["y0"] * 256) / 8 - m13["y0"] * 256, "w": m16["w"], "h": m16["h"]},
         "from": "СКЛАД", "to": "ФЕРМА БЕНУА"}
json.dump(props, open(d / "map_props.json", "w"), ensure_ascii=False); print(len(pts), "точек; старт", pts[0], "финиш", pts[-1], props["map16"])
