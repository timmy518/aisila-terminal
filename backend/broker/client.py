"""토스 조회 요청과 재시도."""
import time

import requests

from broker.diagnosis import hint
from broker.errors import TossError
from broker.feedback import learn
from broker.limits import ALLOWED
from broker.notices import http_notice
from broker.pacing import pace
from broker.quota import group
from broker.response import safe_json
from broker.state import STATE, TOKEN, TOKEN_LOCK
from broker.tokens import token
from broker.transport import API, HTTP

def get(path, params=None, retry=True):
    """조회 한 번 (허용된 GET 주소만). 묶음 빠르기를 지키고, 토큰이 끝났거나 죽었으면 한 번만 다시 받아 다시 부른다. 성공하면 result 를 준다"""
    name = next((g for rx, g in ALLOWED if rx.match(path)), None)
    if name is None: raise TossError("call", "not-allowed", f"이 모듈은 {path} 를 부르지 않습니다 (시세·종목 조회만)")
    pace(name)  # 차례를 먼저 기다린 뒤 토큰을 쥔다 — 429 로 오래 멈춘 동안 낡은 토큰을 쥐고 있지 않게 (11-06)
    tok = token()
    g = group(name); g["calls"] += 1
    with g["lock"]:
        g["hist"].append(time.time())
        if len(g["hist"]) > 400: del g["hist"][:200]
    try: res = HTTP.get(API + path, params=params or {}, headers={"Authorization": "Bearer " + tok}, timeout=15)
    except requests.RequestException as e: raise TossError("call", "network", f"{path}: 연결 실패 ({type(e).__name__})")
    learn(name, res)
    body = safe_json(res)
    if res.status_code == 200: return body.get("result")
    err = body.get("error") if isinstance(body.get("error"), dict) else {}
    code, message = http_notice(res.status_code, err)
    if res.status_code == 401 and code in ("expired-token", "invalid-token", "token-revoked") and retry:
        if code == "token-revoked": TOKEN["revoked"] += 1
        with TOKEN_LOCK:  # 이 요청이 쓴 토큰일 때만 지운다 — 다른 스레드가 이미 새로 받았으면 그대로 쓴다 (11-06: 지우면 10초 동안 REST 가 모두 실패했다)
            if TOKEN["value"] == tok: TOKEN.update(value="", until=0.0)
        return get(path, params, retry=False)
    if res.status_code == 429 and retry:
        return get(path, params, retry=False)  # pace()가 Retry-After 만큼 기다린 뒤 한 번 더
    STATE["error"] = f"{time.strftime('%H:%M:%S')} {path} {message}"
    raise TossError("call", code, message, hint(res.status_code, code))
