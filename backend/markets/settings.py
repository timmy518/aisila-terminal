"""시장 설정과 데이터 경로."""
import json
import os

import secret_vault

# 저장 위치. .env에 TERMINAL_DATA_DIR를 주면 그 경로(컨테이너 안에서 보이는 경로)를 쓰고, 없으면 backend/data 폴더
DATA_DIR = secret_vault.data_dir()

# 일반 설정은 data/settings.json, API 키·비밀값은 AES-256-GCM 암호화 볼트(data/secrets.enc.json)에 보관한다.
SETTINGS_FILE = os.path.join(DATA_DIR, "settings.json")
SETTINGS_TEMPLATE = {"gemini_model": "gemini-3.5-flash-lite", "translate_always": False,
                     "google_poll_sec": 2, "naver_poll_sec": 2, "news_backup": False, "news_backup_dir": "/news_backup", "news_backup_raw": False}


def settings():
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f: return json.load(f)
    except FileNotFoundError:
        try:  # 처음에는 빈 틀을 만들어 둔다
            os.makedirs(DATA_DIR, exist_ok=True)
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f: json.dump(SETTINGS_TEMPLATE, f, indent=2)
        except OSError: pass
    except (OSError, ValueError) as e:
        print(f"[market] settings.json을 읽지 못함: {e}")
    return {}
