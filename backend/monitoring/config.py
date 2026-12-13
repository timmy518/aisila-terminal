"""관제 설정 조회."""
import json
import os

import secret_vault
from monitoring.cache import cached

SETTINGS_FILE = os.path.join(secret_vault.data_dir(), "settings.json")


def conf(name):
    if secret_vault.is_secret_key(name):
        return secret_vault.get_secret(name)
    def read():
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f: return json.load(f)
        except Exception: return {}
    return str(cached("settings", 10, read).get(name) or "").strip()
