"""계정 정보 변경 경로."""
import secrets
import time

from fastapi import Body, Request

import secret_vault
from access_control.account_file import save
from access_control.bootstrap import state
from access_control.cookies import give_cookie
from access_control.passwords import check_new, digest, same
from access_control.policy import COOKIE
from access_control.request import who
from access_control.responses import say
from access_control.session import session_of
from access_control.state import FAILS, LOCK
from access_control.throttle import blocked
from access_control.user import set_user


def auth_change(request: Request, body: dict = Body(default={})):
    """아이디·비밀번호 바꾸기 (로그인한 채로, 지금 비밀번호를 한 번 더 넣어야 한다). 바꾸면 다른 기기의 로그인은 모두 풀린다"""
    try: s = state()
    except secret_vault.VaultError: return say(False, "보안 키 저장소를 읽지 못했습니다. 마스터키 마운트를 확인해 주세요", 503)
    user = s.get("user")
    if not user or session_of(s, request.cookies.get(COOKIE)) is None: return say(False, "로그인이 필요합니다", 401)
    ip = who(request)
    if blocked(ip): return say(False, "잠시 뒤에 다시 해 주세요", 429)
    if not same(digest(str(body.get("pw_now") or ""), user["salt"]), user["hash"]):
        with LOCK: FAILS.setdefault(ip, []).append(time.time())
        return say(False, "지금 비밀번호가 맞지 않습니다", 403)
    uid, pw = str(body.get("id") or user["id"]).strip(), str(body.get("pw") or "")
    bad = check_new(uid, pw or "x" * 8)
    if bad: return say(False, bad, 400)
    with LOCK:
        if pw: set_user(s, uid, pw)
        else: user.update(id=uid, ver=secrets.token_hex(8)); save(s)
    return give_cookie(say(True, "바꿨습니다. 다른 기기에서는 다시 로그인해야 합니다"), request, s)
