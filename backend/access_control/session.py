"""로그인 세션 서명과 확인."""
import base64
import hashlib
import hmac
import json
import time

from access_control.secrets import _session_secret

def sign(s, payload):
    raw = base64.urlsafe_b64encode(json.dumps(payload, separators=(",", ":")).encode()).decode().rstrip("=")
    return raw + "." + hmac.new(bytes.fromhex(_session_secret()), raw.encode(), hashlib.sha256).hexdigest()


def session_of(s, token):
    """쿠키가 맞으면 그 내용을. 서명이 다르거나, 기한이 지났거나, 계정이 바뀐 뒤의 옛 쿠키면 None"""
    try:
        raw, mac = str(token or "").split(".", 1)
        sec = _session_secret()
        if not sec or not hmac.compare_digest(mac, hmac.new(bytes.fromhex(sec), raw.encode(), hashlib.sha256).hexdigest()): return None
        p = json.loads(base64.urlsafe_b64decode(raw + "=" * (-len(raw) % 4)))
        user = s.get("user") or {}
        return p if p.get("exp", 0) > time.time() and p.get("ver") == user.get("ver") and p.get("id") == user.get("id") else None
    except Exception: return None
