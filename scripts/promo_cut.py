#!/usr/bin/env python3
"""Нарезка промо из нескольких исходников по сетке долей. usage: promo_cut.py <проект>
projects/<p>/shots.json: {bpm, fps, dir, sources:{имя:файл}, shots:[{beat,n,src,ss,mode,fx,fy,zoom,rate,pre,zoom_fx,transition,sfx,solid}]}
mode: native (вертикаль, кроп по центру) | fill (горизонталь -> 9:16 кроп вокруг fx,fy с увеличением zoom) | fit (кадр по ширине на размытом фоне)
Пишет templates/public/cut.mp4 (без звука) и projects/<p>/map.json (сегменты для Remotion)."""
import hashlib, json, pathlib, subprocess, sys, tempfile
root = pathlib.Path(__file__).resolve().parent.parent
proj = sys.argv[1]; d = root / "projects" / proj
cfg = json.load(open(d / "shots.json")); FPS = cfg.get("fps", 30); BPM = cfg["bpm"]
src_dir = (root / cfg["dir"]).resolve()
frame = lambda beat: round(beat * 60 / BPM * FPS)
TAIL = "fps={fps},eq=contrast=1.06:saturation=1.15,cas=0.45"

def vf(s):
    m = s.get("mode", "native"); fx, fy, z = s.get("fx", .5), s.get("fy", .5), s.get("zoom", 1.0)
    rate = s.get("rate", 1.0)
    pts = f"setpts=PTS/{rate}," if rate != 1.0 else ""
    slow = "framerate=fps=60,fps=30," if rate < 1.0 else ""
    base = f"fps={FPS},{pts}{slow}"
    if m == "native":
        return None, base + f"scale=1080:1920:flags=lanczos:force_original_aspect_ratio=increase,crop=1080:1920:(iw-1080)*{fx}:(ih-1920)*{fy}," + TAIL.format(fps=FPS)
    if m == "fill":
        return None, base + (f"crop=w='trunc(ih*9/16/{z}/2)*2':h='trunc(ih/{z}/2)*2':x='clip(iw*{fx}-ow/2,0,iw-ow)':y='clip((ih-oh)*{fy},0,ih-oh)',"
                             f"scale=1080:1920:flags=lanczos," + TAIL.format(fps=FPS))
    if m == "fit":
        pre = (s["pre"] + ",") if s.get("pre") else ""
        fz = s.get("fz", 1.0)
        crop = f"crop=w='trunc(iw/{fz}/2)*2':h=ih:x='clip(iw*{fx}-ow/2,0,iw-ow)':y=0," if fz != 1.0 else ""
        fc = (f"[0:v]{base}{pre}split[a][b];[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,gblur=sigma=30,eq=brightness=-0.12:saturation=1.15[bg];"
              f"[b]{crop}scale=1080:-2:flags=lanczos[fg];[bg][fg]overlay=(W-w)/2:(H-h)*{fy}," + TAIL.format(fps=FPS) + "[o]")
        return fc, None
    raise SystemExit(f"неизвестный mode {m}")

tmp = d / "clips"; tmp.mkdir(exist_ok=True); clips, segs = [], []
VER = "v2"   # меняйте при изменении фильтров, чтобы сбросить кеш
for i, s in enumerate(cfg["shots"]):
    f0, f1 = frame(s["beat"]), frame(s["beat"] + s["n"]); N = f1 - f0
    key = hashlib.md5((VER + json.dumps({k: v for k, v in s.items() if k not in ("zoom_fx", "transition", "sfx")}, sort_keys=True) + f"{N}{cfg['sources'].get(s.get('src'),'')}").encode()).hexdigest()[:12]
    out = tmp / f"{key}.mp4"
    enc = ["-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-pix_fmt", "yuv420p", "-r", str(FPS), "-frames:v", str(N), str(out)]
    if s.get("solid"):
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c={s['solid']}:s=1080x1920:r={FPS}"] + enc
    else:
        fc, simple = vf(s); rate = s.get("rate", 1.0)
        pre_in = ["-ss", str(s["ss"]), "-t", str(N / FPS * rate + 0.6), "-i", str(src_dir / cfg["sources"][s["src"]])]
        cmd = ["ffmpeg", "-y", "-loglevel", "error"] + pre_in + (["-filter_complex", fc, "-map", "[o]"] if fc else ["-vf", simple]) + enc
    if not out.exists(): subprocess.run(cmd, check=True)
    clips.append(out)
    segs.append({"start": round(f0 / FPS, 4), "end": round(f1 / FPS, 4), "zoom": s.get("zoom_fx", [1.0, 1.0]), "transition": s.get("transition"), "sfx": s.get("sfx"), "src": s.get("src") or "solid", "beat": s["beat"], "n": s["n"]})
lst = d / "list.txt"; lst.write_text("".join(f"file '{c}'\n" for c in clips))
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(root / "templates/public/cut.mp4")], check=True)
total = segs[-1]["end"]
json.dump({"duration": total, "bpm": BPM, "segments": segs, "overlays": cfg.get("overlays", {})}, open(d / "map.json", "w"), ensure_ascii=False, indent=1)
print(f"{len(segs)} планов, {total:.2f} с, {BPM} BPM")
