"""계정 비밀번호 재설정 경로."""
import hashlib
import time

from fastapi import Body, Request

import secret_vault
from access_control.bootstrap import state
from access_control.cookies import give_cookie
from access_control.passwords import check_new, same
from access_control.request import who
from access_control.responses import say
from access_control.state import FAILS, LOCK, RESET
from access_control.throttle import blocked
from access_control.user import set_user


def auth_reset(request: Request, body: dict = Body(default={})):
    """메일로 받은 1회용 코드로 새 비밀번호를 정한다 (다섯 번 틀리면 코드는 못 쓰게 된다)"""
    try: s = state()
    except secret_vault.VaultError: return say(False, "보안 키 저장소를 읽지 못했습니다. 마스터키 마운트를 확인해 주세요", 503)
    user = s.get("user")
    ip = who(request)
    if blocked(ip): return say(False, "잠시 뒤에 다시 해 주세요", 429)
    with LOCK:
        live = bool(RESET) and RESET["exp"] > time.time() and RESET["tries"] < 5
        good = live and same(hashlib.sha256(str(body.get("code") or "").strip().encode("utf-8")).hexdigest(), RESET["hash"])
        if live and not good: RESET["tries"] += 1
    if not user or not good:
        with LOCK: FAILS.setdefault(ip, []).append(time.time())
        return say(False, "코드가 맞지 않거나 기한이 지났습니다. 메일을 다시 받아 주세요", 403)
    bad = check_new(user["id"], str(body.get("pw") or ""))
    if bad: return say(False, bad, 400)
    with LOCK: set_user(s, user["id"], str(body["pw"])); RESET.clear()
    return give_cookie(say(True, "비밀번호를 바꿨습니다"), request, s)
