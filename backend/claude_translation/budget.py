"""번역 중지와 월간 한도 확인."""
import time

import secret_vault
from claude_translation.files import stopped
from claude_translation.restore import _load
from claude_translation.state import LOCK, U

def _check_cap(conf):
    if stopped(): raise RuntimeError("Claude 사용 중지 (data/claude_off.json)")  # 12-12
    key = secret_vault.get_secret("claude_api_key")
    if not key: raise RuntimeError("열쇠 없음")
    cap = float(conf.get("claude_month_usd") or 0)
    with LOCK:
        _load()
        if cap > 0 and U["month"] == time.strftime("%Y-%m") and U["usd"] >= cap: raise RuntimeError(f"이달 상한 ${cap:g} 도달")
    return key
