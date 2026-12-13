"""계정 메일 설정 경로."""
import re
import time

from fastapi import Body, Request

import secret_vault
from access_control.account_file import save
from access_control.bootstrap import state
from access_control.passwords import digest, same
from access_control.policy import COOKIE, RE_HOST, RE_MAIL, SMTP_OF
from access_control.request import who
from access_control.responses import say
from access_control.secrets import setting
from access_control.session import session_of
from access_control.state import FAILS, LOCK
from access_control.throttle import blocked


def auth_mail(request: Request, body: dict = Body(default={})):
    """메일 설정 넣기·바꾸기 (로그인한 채로, 지금 비밀번호를 한 번 더). 받을 주소를 바꾸면 계정을 되찾는 길이 바뀌므로 비밀번호를 확인한다. 답에 메일 비밀번호를 싣지 않는다"""
    try:
        s = state()
    except secret_vault.VaultError:
        return say(False, "보안 키 저장소를 읽지 못했습니다. 마스터키 마운트를 확인해 주세요", 503)
    user = s.get("user")
    if not user or session_of(s, request.cookies.get(COOKIE)) is None: return say(False, "로그인이 필요합니다", 401)
    ip = who(request)
    if blocked(ip): return say(False, "잠시 뒤에 다시 해 주세요", 429)
    if not same(digest(str(body.get("pw_now") or ""), user["salt"]), user["hash"]):
        with LOCK: FAILS.setdefault(ip, []).append(time.time())
        return say(False, "맨 아래 '이 사이트 로그인 비밀번호' 칸이 맞지 않습니다. 메일 앱 비밀번호가 아니라, AISiLa Terminal 에 로그인할 때 쓰는 비밀번호를 넣어 주세요", 403)
    text = lambda key: str(body.get(key) or "").strip()
    addr, to, host, port, pw = text("user"), text("to"), text("host"), text("port"), str(body.get("pass") or "")
    if not addr and not to and not pw:
        with LOCK:
            s.pop("mail", None); save(s)
            secret_vault.delete_secret("auth.mail_pass")
        return say(True, "메일 설정을 지웠습니다")
    if not RE_MAIL.match(addr): return say(False, "보내는 메일 주소를 확인해 주세요", 400)
    if to and not RE_MAIL.match(to): return say(False, "받을 주소를 확인해 주세요", 400)
    if host and not RE_HOST.match(host): return say(False, "메일 서버 이름을 확인해 주세요", 400)
    if port and not (port.isdigit() and 0 < int(port) < 65536): return say(False, "포트는 숫자로 (보통 587 이나 465)", 400)
    if len(pw) > 256: return say(False, "앱 비밀번호가 너무 깁니다", 400)
    gmail = (host or SMTP_OF.get(addr.rpartition("@")[2].lower(), ("smtp.gmail.com",))[0]) == "smtp.gmail.com"
    if gmail: pw = "".join(pw.split())  # 구글은 앱 비밀번호를 네 글자씩 띄어 보여 준다
    if gmail and pw and not re.fullmatch(r"[A-Za-z]{16}", pw): return say(False, "구글 앱 비밀번호는 영문 16자입니다 (구글이 네 글자씩 띄어 보여 줍니다). 평소 구글 비밀번호로는 메일을 보낼 수 없습니다 — 아래 '앱 비밀번호' 링크에서 만들어 넣어 주세요", 400)
    pw = pw or secret_vault.get_secret("auth.mail_pass") or setting("mail_pass")  # 비워 두면 넣어 둔 것을 그대로
    if not pw: return say(False, "앱 비밀번호를 넣어 주세요", 400)
    with LOCK:
        secret_vault.set_secret("auth.mail_pass", pw)
        s["mail"] = {"user": addr, "to": to, "host": host, "port": port, "at": time.strftime("%Y-%m-%d %H:%M:%S")}
        save(s)
    return say(True, "메일 설정을 저장했습니다. '메일 시험 보내기'로 실제로 오는지 확인해 보세요")
