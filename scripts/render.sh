#!/usr/bin/env bash
# render.sh <исходник> <пресет.json> <выход.mp4> [модель whisper]
# Этапы: вырезать тишину -> транскрипт по словам -> (TODO) рендер Remotion с субтитрами.
set -euo pipefail
SRC="$1"; PRESET="$2"; OUT="$3"; MODEL="${4:-small}"
cd "$(dirname "$0")/.."
PY=python3; [ -x .venv/bin/python ] && PY=.venv/bin/python
AE=auto-editor; [ -x .venv/bin/auto-editor ] && AE=.venv/bin/auto-editor
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT

REMOVE=$($PY -c "import json,sys;print(json.load(open(sys.argv[1]))['cuts']['remove_silence'])" "$PRESET")
if [ "$REMOVE" = "True" ]; then
  TH=$($PY -c "import json,sys;print(json.load(open(sys.argv[1]))['cuts']['silence_threshold_db'])" "$PRESET")
  $AE "$SRC" --edit "audio:threshold=${TH}dB" --output "$W/cut.mp4"
else
  cp "$SRC" "$W/cut.mp4"
fi
$PY scripts/transcribe.py "$W/cut.mp4" --model "$MODEL" > "$W/words.json"
# TODO: после появления шаблона Remotion — npx remotion render с words.json и пресетом.
# Пока отдаём нарезанное видео в формате 9:16 (кадрирование по центру).
ffmpeg -y -loglevel error -i "$W/cut.mp4" -vf "crop='min(iw,ih*9/16)':ih,scale=1080:1920" \
  -c:v libx264 -preset veryfast -crf 20 -c:a aac "$OUT"
cp "$W/words.json" "$(dirname "$OUT")/words.json"
