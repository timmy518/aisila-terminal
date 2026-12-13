"""계정 로그인 경로."""
import time

from fastapi import Body, Request

import secret_vault
from access_control.bootstrap import state
from access_control.cookies import give_cookie
from access_control.passwords import digest, same
from access_control.request import who
from access_control.responses import say
from access_control.state import FAILS, LOCK
from access_control.throttle import blocked


def auth_login(request: Request, body: dict = Body(default={})):
    ip, wait = who(request), 0
    wait = blocked(ip)
    if wait: return say(False, f"틀린 시도가 많아 잠시 잠겼습니다. {wait // 60 + 1}분 뒤에 다시 해 주세요", 429)
    try: s = state()
    except secret_vault.VaultError: return say(False, "보안 키 저장소를 읽지 못했습니다. 마스터키 마운트를 확인해 주세요", 503)
    user = s.get("user")
    if not user: return say(False, "아직 계정이 없습니다. 먼저 계정을 만들어 주세요", 409)
    good = same(str(body.get("id") or "").strip(), user["id"]) & same(digest(str(body.get("pw") or ""), user["salt"]), user["hash"])
    if not good:
        with LOCK: FAILS.setdefault(ip, []).append(time.time())
        return say(False, "아이디나 비밀번호가 맞지 않습니다", 401)
    with LOCK: FAILS.pop(ip, None)
    return give_cookie(say(True), request, s)
