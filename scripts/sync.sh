#!/usr/bin/env bash
# Обмен файлами с сервером 194 (хост video-server из ~/.ssh/config).
#   sync.sh up   <файл|папка>   — залить исходник в /srv/video/input
#   sync.sh down [имя]          — забрать готовое из /srv/video/output в ./output
#   sync.sh ls                  — что лежит на сервере
#   sync.sh rm   <имя>          — удалить с сервера после публикации
set -euo pipefail
H="${VIDEO_HOST:-video-server}"; R=/srv/video
cd "$(dirname "$0")/.."
case "${1:-}" in
  up)   rsync -avP --partial "${@:2}" "$H:$R/input/" 2>/dev/null || rsync -avP --partial "${@:2}" "$H:$R/input/" ;;
  down) rsync -avP --partial "$H:$R/output/${2:-}" output/ ;;
  ls)   ssh "$H" "ls -lhS $R/input $R/output; df -h $R | tail -1" ;;
  rm)   ssh "$H" "rm -rv $R/input/'$2' $R/output/'$2' 2>/dev/null; true" ;;
  *)    sed -n '2,6p' "$0"; exit 1 ;;
esac
