#!/usr/bin/env bash
# enhance.sh <вход> <выход.mp4>  — улучшение качества исходника для вертикальных роликов.
# Видео: стабилизация, 30 fps (усреднение кадров = естественный motion blur), шумодав, цвет, резкость.
# Звук: срез низов, шумодав, компрессия, нормализация -14 LUFS. Поворот из метаданных применяется автоматически.
set -euo pipefail
IN="$1"; OUT="$2"
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
FPS_IN=$(ffprobe -v error -select_streams v:0 -show_entries stream=r_frame_rate -of csv=p=0 "$IN" | awk -F/ '{printf "%d",$1/$2+0.5}')
MIX=$(( FPS_IN / 30 )); [ "$MIX" -lt 1 ] && MIX=1
MIX=${ENH_MIX:-$MIX}   # ENH_MIX=2 — меньше «призраков» на быстрых жестах (по умолчанию усредняем все кадры)
PRE="fps=${FPS_IN},scale=1080:1920:flags=lanczos:force_original_aspect_ratio=increase,crop=1080:1920"
# Проход 1: анализ движения
ffmpeg -y -loglevel error -i "$IN" -vf "${PRE},vidstabdetect=shakiness=6:accuracy=15:result=$W/t.trf" -an -f null -
# Звук
AF="highpass=f=80,afftdn=nf=-30,acompressor=threshold=-20dB:ratio=3:attack=5:release=80,loudnorm=I=-14:TP=-1.5:LRA=11"
# Проход 2: стабилизация + остальное
VF="${PRE},vidstabtransform=input=$W/t.trf:smoothing=20:zoom=2:optzoom=0,"
[ "$MIX" -gt 1 ] && VF+="tmix=frames=${MIX}:weights='$(printf '1 %.0s' $(seq 1 $MIX))',"
VF+="fps=30,hqdn3d=4:3:6:6,eq=gamma=1.18:contrast=1.08:saturation=1.1,curves=all='0/0 0.12/0.17 0.5/0.55 1/1',unsharp=5:5:0.6:5:5:0.0,cas=0.3"
ffmpeg -y -loglevel error -i "$IN" -vf "$VF" -af "$AF" \
  -c:v libx264 -preset medium -crf 17 -pix_fmt yuv420p -profile:v high \
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 \
  -c:a aac -b:a 192k -ar 48000 -movflags +faststart "$OUT"
