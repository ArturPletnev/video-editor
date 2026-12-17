#!/usr/bin/env python3
"""Склеить карту из тайлов OpenStreetMap (бесплатно, без ИИ): map_tiles.py lon0 lat0 lon1 lat1 zoom выход.png [--pad N]
Печатает пиксельные координаты точки (lon,lat) в склейке через функцию to_px. Тайлы кешируются в projects/fermamap/tiles.
Политика OSM: свой User-Agent, пауза между запросами, подпись «© OpenStreetMap contributors» в кадре."""
import sys, math, time, pathlib, urllib.request, json
import numpy as np, cv2
root = pathlib.Path(__file__).resolve().parent.parent; cache = root / "projects/fermamap/tiles"; cache.mkdir(parents=True, exist_ok=True)
def tile_xy(lon, lat, z):
    n = 2 ** z; x = (lon + 180) / 360 * n; y = (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n; return x, y
def get(z, x, y):
    f = cache / f"{z}_{x}_{y}.png"
    if not f.exists():
        r = urllib.request.Request(f"https://tile.openstreetmap.org/{z}/{x}/{y}.png", headers={"User-Agent": "video-route-tool/1.0"})
        f.write_bytes(urllib.request.urlopen(r, timeout=30).read()); time.sleep(1.1)
    return cv2.imread(str(f))
if __name__ == "__main__":
    lon0, lat0, lon1, lat1, z = float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), int(sys.argv[5]); out = sys.argv[6]
    pad = int(sys.argv[sys.argv.index("--pad") + 1]) if "--pad" in sys.argv else 1
    xa, ya = tile_xy(lon0, lat1, z); xb, yb = tile_xy(lon1, lat0, z)       # lat1 — север
    X0, X1, Y0, Y1 = int(xa) - pad, int(xb) + pad, int(ya) - pad, int(yb) + pad
    big = np.zeros(((Y1 - Y0 + 1) * 256, (X1 - X0 + 1) * 256, 3), np.uint8)
    for ty in range(Y0, Y1 + 1):
        for tx in range(X0, X1 + 1): big[(ty - Y0) * 256:(ty - Y0 + 1) * 256, (tx - X0) * 256:(tx - X0 + 1) * 256] = get(z, tx, ty)
    cv2.imwrite(out, big); json.dump({"z": z, "x0": X0, "y0": Y0, "w": big.shape[1], "h": big.shape[0]}, open(out.replace(".png", ".json"), "w"))
    print(out, big.shape[1], "x", big.shape[0], "тайлов", (X1 - X0 + 1) * (Y1 - Y0 + 1))
