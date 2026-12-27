#!/usr/bin/env python3
"""Авторизация YouTube (только чтение). Один раз: откроется браузер, войти аккаунтом канала.
Клиент: .secrets/youtube_client.json, токен: .secrets/youtube_token.json (оба в .gitignore)."""
import pathlib
from google_auth_oauthlib.flow import InstalledAppFlow
S = pathlib.Path(__file__).resolve().parent.parent / ".secrets"
SCOPES = ["https://www.googleapis.com/auth/youtube.readonly", "https://www.googleapis.com/auth/yt-analytics.readonly"]
creds = InstalledAppFlow.from_client_secrets_file(S / "youtube_client.json", SCOPES).run_local_server(port=0, open_browser=True)
(S / "youtube_token.json").write_text(creds.to_json()); (S / "youtube_token.json").chmod(0o600)
print("готово: токен сохранён")
