#!/usr/bin/env python3
"""Ролик эспрессо-мартини: ИИ-клип по фото 1 + ролик приготовления Артура (640x360, fit на чёрном) + ИИ-клип по фото 2.
Стыки через fadeblack. Звук: родной трек ролика Артура (120 BPM), для 1-й и 3-й частей берётся из него же (конец трека -> начало, начало -> после конца),
звук ИИ-клипов (бессвязная «речь») выбрасывается. usage: build_martini.py [--logo]  -> output/espresso_martini_{final2|final2_logo}.mp4"""
import pathlib, subprocess, sys
root = pathlib.Path(__file__).resolve().parent.parent; logo = "--logo" in sys.argv
A, V, C = root / "input/ai/m2_1.mp4", root / "input/inbox/1797857304850.mp4", root / "input/ai/m2_2.mp4"
d = .4; PRE = 2.6; la = 1.95 if logo else 0   # PRE: длина 1-й части до начала ролика Артура; la: сдвиг из-за логотипа
F = "fps=30,scale=1080:1920:flags=lanczos,eq=contrast=1.04:saturation=1.06,unsharp=5:5:0.4:5:5:0.0,setsar=1,settb=1/30000,format=yuv420p"
L = "setpts=PTS-STARTPTS,fps=30,scale=1080:1920,setsar=1,settb=1/30000,format=yuv420p"
ins = (["-i", str(root / "output/w2_logo.mp4")] if logo else []) + ["-i", str(A), "-i", str(V), "-i", str(C)] + (["-i", str(root / "output/w2_end.mp4")] if logo else [])
k = 1 if logo else 0
fc = []
if logo: fc.append(f"[0:v]{L}[l]")
fc += [f"[{k}:v]setpts=PTS-STARTPTS,{F}[a]",
       f"[{k+1}:v]setpts=PTS-STARTPTS,fps=30,scale=1080:608:flags=lanczos,unsharp=5:5:0.5:5:5:0.0,pad=1080:1920:0:656:black,setsar=1,settb=1/30000,format=yuv420p[b]",
       f"[{k+2}:v]setpts=PTS-STARTPTS,{F}[c]"]
t_b = la + PRE; t_c = t_b + 10 - d  # t_b, t_c: моменты начала 2-й и 3-й частей
chain = "[a]"
if logo: fc.append(f"[l][a]xfade=transition=fade:duration=0.25:offset={la:.2f},settb=1/30000[x0]"); chain = "[x0]"
fc.append(f"{chain}[b]xfade=transition=fadeblack:duration={d}:offset={t_b:.2f},settb=1/30000[x1]")
fc.append(f"[x1][c]xfade=transition=fadeblack:duration={d}:offset={t_c:.2f},settb=1/30000[x2]")
end = t_c + 3.0
if logo: fc.append(f"[{k+3}:v]{L}[e]"); fc.append(f"[x2][e]xfade=transition=fade:duration=0.3:offset={end - .3:.2f}[x3]"); last = "[x3]"; end += 4.1 - .3
else: last = "[x2]"
fc.append(f"{last}format=yuv420p[v]")
pre_len = PRE; post_len = 3.0 - d + d  # хвост музыки после конца ролика Артура
fc.append(f"[{k+1}:a]aresample=48000,aformat=channel_layouts=stereo,asplit=3[m1][m2][m3]")
fc.append(f"[m1]atrim={10.0 - (PRE):.2f}:10.0,asetpts=PTS-STARTPTS,afade=t=in:d=0.25[p1]")
fc.append(f"[m3]atrim=0:{3.0 - d:.2f},asetpts=PTS-STARTPTS,afade=t=out:st={3.0 - d - 1.2:.2f}:d=1.2[p3]")
fc.append(f"[p1][m2][p3]concat=n=3:v=0:a=1,adelay={int(la * 1000)}|{int(la * 1000)},apad,loudnorm=I=-14:TP=-1.5:LRA=11[aud]")
out = root / f"output/espresso_martini_final2{'_logo' if logo else ''}.mp4"
(root / "projects/m2/f3.filter").write_text(";\n".join(fc))
r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *ins, "-filter_complex_script", str(root / "projects/m2/f3.filter"), "-map", "[v]", "-map", "[aud]", "-t", f"{end:.2f}",
    "-c:v", "libx264", "-crf", "17", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)], capture_output=True, text=True)
print(r.stderr[-800:] or f"ГОТОВО {out.name} {end:.2f} с")
