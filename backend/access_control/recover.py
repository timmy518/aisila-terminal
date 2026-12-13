"""계정 복구 메일 경로."""
import hashlib
import secrets
import time

import secret_vault
from access_control.bootstrap import state
from access_control.mail_delivery import send_mail
from access_control.responses import say
from access_control.state import LOCK, MAILS, RESET


def auth_recover():
    """잊었을 때: 정해 둔 주소로 아이디와 1회용 코드(15분)를 보낸다. 5분에 한 번, 하루 다섯 번까지. 받는 주소는 설정에 적힌 것뿐이다 (여기서 받지 않는다)"""
    try: s = state()
    except secret_vault.VaultError: return say(False, "보안 키 저장소를 읽지 못했습니다. 마스터키 마운트를 확인해 주세요", 503)
    user = s.get("user")
    if not user: return say(False, "아직 계정이 없습니다", 409)
    now = time.time()
    with LOCK:
        MAILS[:] = [t for t in MAILS if now - t < 86400]
        if MAILS and now - MAILS[-1] < 300: return say(False, "방금 보냈습니다. 5분 뒤에 다시 보낼 수 있습니다", 429)
        if len(MAILS) >= 5: return say(False, "오늘은 더 보낼 수 없습니다 (하루 다섯 번)", 429)
        code = "".join(secrets.choice("0123456789") for _ in range(8))
        RESET.clear(); RESET.update(hash=hashlib.sha256(code.encode()).hexdigest(), exp=now + 900, tries=0)
        MAILS.append(now)
    err = send_mail("AISiLa Terminal 계정 확인", f"AISiLa Terminal 의 계정 확인 메일입니다.\n\n아이디: {user['id']}\n1회용 코드: {code}  (15분 동안, 한 번만 쓸 수 있습니다)\n\n로그인 화면의 '비밀번호를 잊었을 때'에 이 코드와 새 비밀번호를 넣으면 비밀번호가 바뀝니다.\n비밀번호 자체는 서버에 저장돼 있지 않아 보내 드릴 수 없습니다.\n직접 요청한 것이 아니면 이 메일을 무시하세요 (코드를 쓰지 않으면 아무것도 바뀌지 않습니다).\n")
    if err:
        with LOCK: RESET.clear(); MAILS.pop()
        return say(False, err, 502)
    return say(True, "정해 둔 주소로 아이디와 1회용 코드를 보냈습니다. 받은 편지함(없으면 스팸함)을 확인해 주세요")
