"""토스 설정 조회."""
import json
import os
import re
import time

import secret_vault
from broker.state import STATE
from secret_vault import data_dir

DATA_DIR = data_dir()
SETTINGS_FILE = os.path.join(DATA_DIR, "settings.json")
KEYS = {"toss_client_id": "토스증권 Open API client_id", "toss_client_secret": "토스증권 Open API client_secret"}
RE_KEY_VALUE = re.compile(r"^[!-~]{0,512}$")  # 보이는 아스키만 (띄어쓰기·줄바꿈 없음)
DDNS_KEY = "nas_ddns"  # 공인 IP 안내용 NAS 주소(DDNS) — 값은 data/settings.json 의 nas_ddns (저장소에 안 올림, 11-06). 비우면 안내에 IP를 안 붙인다


def conf(name):
    """비밀 키는 암호화 볼트에서 호출 시점에 복호화, 그 밖 일반 설정은 settings.json(10초 보관)"""
    if secret_vault.is_secret_key(name):
        return secret_vault.get_secret(name)
    at, d = STATE["settings"]
    if time.time() - at > 10:
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f: d = json.load(f)
        except Exception: d = {}
        STATE["settings"] = (time.time(), d)
    return str(d.get(name) or "").strip()
