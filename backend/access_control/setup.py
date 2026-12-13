"""최초 계정 등록 경로."""
import os
import time

from fastapi import Body, Request

import secret_vault
from access_control.bootstrap import state
from access_control.cookies import give_cookie
from access_control.passwords import check_new, same
from access_control.paths import CODE_FILE
from access_control.request import who
from access_control.responses import say
from access_control.state import FAILS, LOCK
from access_control.throttle import blocked
from access_control.user import set_user


def auth_setup(request: Request, body: dict = Body(default={})):
    """계정 만들기 (계정이 없을 때만). 서버의 data/auth_setup_code.txt 에 적힌 설정 코드가 맞아야 한다"""
    ip = who(request)
    if blocked(ip): return say(False, "잠시 뒤에 다시 해 주세요", 429)
    try: s = state()
    except secret_vault.VaultError: return say(False, "보안 키 저장소를 읽지 못했습니다. 마스터키 마운트를 확인해 주세요", 503)
    if s.get("user"): return say(False, "이미 계정이 있습니다. 로그인해 주세요", 409)
    try:
        with open(CODE_FILE, "r", encoding="utf-8") as f: code = f.read().strip()
    except OSError: code = ""
    if not code or not same(str(body.get("code") or "").strip(), code):
        with LOCK: FAILS.setdefault(ip, []).append(time.time())
        return say(False, "설정 코드가 맞지 않습니다 (서버의 data/auth_setup_code.txt 에 적혀 있습니다)", 403)
    bad = check_new(str(body.get("id") or "").strip(), str(body.get("pw") or ""))
    if bad: return say(False, bad, 400)
    with LOCK: set_user(s, str(body["id"]).strip(), str(body["pw"]))
    try: os.remove(CODE_FILE)
    except OSError: pass
    return give_cookie(say(True, "계정을 만들었습니다"), request, s)
