"""로그인 초기 상태 준비."""
import os
import secrets

import secret_vault
from access_control.account_file import load
from access_control.paths import CODE_FILE, DATA_DIR
from access_control.secrets import _api_token, _session_secret
from access_control.state import LOCK

def state():
    """서명 열쇠와 스크립트용 표가 없으면 암호화 볼트에 만들어 둔다. 계정이 없으면 설정 코드 파일도 만든다"""
    s = load()
    if _session_secret() and _api_token() and s.get("user"): return s
    with LOCK:
        s = load()
        need = {}
        if not _session_secret(): need["auth.secret"] = secrets.token_hex(32)
        if not _api_token(): need["auth.api_token"] = secrets.token_hex(24)
        if need: secret_vault.set_many(need)
        if not s.get("user") and not os.path.exists(CODE_FILE):
            os.makedirs(DATA_DIR, exist_ok=True)
            with open(CODE_FILE, "w", encoding="utf-8") as f: f.write(secrets.token_hex(4) + "\n")
        return s
