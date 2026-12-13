"""토스 인증 토큰 재사용."""
import time

import requests

from broker.config import conf
from broker.diagnosis import hint
from broker.errors import TossError
from broker.feedback import learn
from broker.notices import http_notice
from broker.pacing import pace
from broker.response import safe_json
from broker.state import TOKEN, TOKEN_LOCK
from broker.transport import API, HTTP

def token(force=False):
    """토큰 (이 서버만 받는다 — 클라이언트당 1개라 새로 받으면 앞의 것이 죽는다). 끝나기 2분 전에 다시 받는다"""
    with TOKEN_LOCK:
        now = time.time()
        if not force and TOKEN["value"] and now < TOKEN["until"] - 120: return TOKEN["value"]
        cid, secret = conf("toss_client_id"), conf("toss_client_secret")
        if not cid or not secret: raise TossError("keys", "no-keys", "열쇠가 없습니다 — 설정 창의 '토스증권 Open API' 칸에 client_id·client_secret 을 넣으세요")
        if TOKEN["fail_at"] and now - TOKEN["fail_at"] < 60: raise TossError("token", "wait", f"토큰 받기가 1분 안에 실패해 잠시 쉽니다: {TOKEN['fail']}")
        if TOKEN["at"] and now - TOKEN["at"] < 10: raise TossError("token", "wait", "토큰을 10초 안에 다시 받지 않습니다 (서로 죽이는 것을 막으려고)")
        pace("AUTH")
        TOKEN["at"] = time.time()
        try: res = HTTP.post(API + "/oauth2/token", data={"grant_type": "client_credentials", "client_id": cid, "client_secret": secret}, timeout=15)
        except requests.RequestException as e:
            TOKEN.update(fail_at=time.time(), fail=f"연결 실패 ({type(e).__name__})")
            raise TossError("token", "network", TOKEN["fail"])
        learn("AUTH", res)
        body = safe_json(res)
        if res.status_code != 200 or not body.get("access_token"):
            err = body.get("error")  # OAuth2 꼴 {"error": "invalid_client", "error_description": …} 또는 공통 꼴 {"error": {"code", "message"}}
            code, message = http_notice(res.status_code, err)
            TOKEN.update(value="", until=0.0, fail_at=time.time(), fail=message)
            raise TossError("token", code, message, hint(res.status_code, code))
        TOKEN.update(value=body["access_token"], until=time.time() + float(body.get("expires_in") or 3600), issued=TOKEN["issued"] + 1, fail_at=0.0, fail="")
        return TOKEN["value"]
