# video-editor

Монтаж сторис, рилс и шортс кодом: Remotion + ffmpeg + Whisper. Работаем вместе с Claude Code.

Правила работы для Claude: [AGENTS.md](AGENTS.md).

## Принцип
Ролики не храним: после публикации удаляем. Храним только стиль (`presets/`, `references/`, `templates/`). Видео живёт на сервере 194, автоочистка через 14 дней. Репозиторий публичный: видео в git и в Actions artifacts не кладём.

## Структура
- `templates/` — шаблоны Remotion (вертикальные 1080×1920)
- `scripts/` — ffmpeg, whisper, yt-dlp, нарезка и т.д.
- `references/` — разборы референсов (reverse engineering)
- `assets/` — шрифты, музыка, звуки
- `input/` — исходники (не в git)
- `output/` — готовые ролики (не в git)

## Установка
```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt   # yt-dlp, faster-whisper, auto-editor, scenedetect
cd templates && npm install                                          # Remotion
```
