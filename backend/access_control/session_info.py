"""계정 상태 응답."""
from fastapi import Request

import secret_vault
from access_control.bootstrap import state
from access_control.identity import logged
from access_control.mail_config import mail_conf
from access_control.mail_errors import masked
from access_control.policy import COOKIE
from access_control.responses import say
from access_control.session import session_of


async def auth_state(request: Request):
    try:
        s = state(); c = mail_conf()
        is_in = logged(request)
    except secret_vault.VaultError:
        return say(False, "보안 키 저장소를 읽지 못했습니다. 마스터키 마운트를 확인해 주세요", 503)
    mine = bool(s.get("user")) and session_of(s, request.cookies.get(COOKIE)) is not None
    out = {"account": bool(s.get("user")), "logged": is_in, "id": (s.get("user") or {}).get("id") if is_in else None,
           "mail": bool(c["user"] and c["pass"]), "mail_to": masked(c["to"]) if is_in else ""}  # 받는 주소는 가린 것도 로그인한 사람에게만
    if mine: out["mail_form"] = {"user": c["user"], **c["raw"], "has_pass": bool(c["pass"]), "server": f"{c['host']}:{c['port']}"}  # 칸을 채워 보여 줄 것 (비밀번호는 싣지 않는다)
    return out
