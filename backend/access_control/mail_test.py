"""계정 메일 시험 경로."""
import time

from fastapi import Request

import secret_vault
from access_control.bootstrap import state
from access_control.mail_config import mail_conf
from access_control.mail_delivery import send_mail
from access_control.mail_errors import masked
from access_control.policy import COOKIE
from access_control.responses import say
from access_control.session import session_of
from access_control.state import LOCK, TESTS


def auth_mailtest(request: Request):
    """메일 시험 (로그인한 채로): 잊기 전에 메일이 오는지 확인한다. 1분에 한 번, 하루 열 번까지"""
    try: s = state()
    except secret_vault.VaultError: return say(False, "보안 키 저장소를 읽지 못했습니다. 마스터키 마운트를 확인해 주세요", 503)
    if not s.get("user") or session_of(s, request.cookies.get(COOKIE)) is None: return say(False, "로그인이 필요합니다", 401)
    now = time.time()
    with LOCK:
        TESTS[:] = [t for t in TESTS if now - t < 86400]
        if TESTS and now - TESTS[-1] < 60: return say(False, "방금 보냈습니다. 1분 뒤에 다시 해 주세요", 429)
        if len(TESTS) >= 10: return say(False, "오늘은 더 보낼 수 없습니다 (하루 열 번)", 429)
        TESTS.append(now)
    err = send_mail("AISiLa Terminal 메일 시험", "AISiLa Terminal 의 메일 시험입니다.\n\n이 메일이 왔다면, 비밀번호를 잊었을 때 로그인 화면의 '비밀번호를 잊었을 때'에서 아이디와 1회용 코드를 이 주소로 받을 수 있습니다.\n")
    if err: return say(False, err, 502)
    return say(True, f"{masked(mail_conf()['to'])} 로 시험 메일을 보냈습니다. 받은 편지함(없으면 스팸함)을 확인해 주세요")
