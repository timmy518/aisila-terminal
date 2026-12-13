"""로그인 보관함 연동."""
import json

import secret_vault
from access_control.paths import SETTINGS_FILE

def _session_secret():
    return secret_vault.get_secret("auth.secret", strict=True)


def _api_token():
    return secret_vault.get_secret("auth.api_token", strict=True)


def setting(name):
    if secret_vault.is_secret_key(name):
        return secret_vault.get_secret(name)
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f: return str(json.load(f).get(name) or "").strip()
    except Exception: return ""
