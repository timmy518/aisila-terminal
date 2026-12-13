"""터미널 로그인과 계정 관리 경로를 등록한다.

main에서 install(app)을 호출하면 로그인 확인을 모든 요청에 적용한다.
최초 계정 설정은 데이터 폴더의 일회용 설정 코드로 확인한다.
비밀번호는 단방향 해시로 저장한다. 계정 복구에는 메일로 보낸 일회용 코드를 쓴다.
세션 기간 및 입력 규칙은 access_control.policy, 메일 설정 우선순위는
access_control.mail_config, 민감한 값 조회는 access_control.secrets에서 관리한다.
"""
from fastapi.responses import HTMLResponse

import secret_vault
from access_control.account_page import account_page
from access_control.bootstrap import state
from access_control.change import auth_change
from access_control.guard import guard
from access_control.login import auth_login
from access_control.login_page import login_page
from access_control.logout import auth_logout
from access_control.mail_settings import auth_mail
from access_control.mail_test import auth_mailtest
from access_control.recover import auth_recover
from access_control.reset import auth_reset
from access_control.secrets import _api_token
from access_control.session_info import auth_state
from access_control.setup import auth_setup

__all__ = ["install", "_api_token"]


def install(app):
    try:
        state()
    except secret_vault.VaultError as e:
        print(f"[auth] 보안 키 저장소 잠김(로그인 차단 유지): {e}")

    app.middleware("http")(guard)
    app.get("/login", response_class=HTMLResponse)(login_page)
    app.get("/auth/state")(auth_state)
    app.post("/auth/mail")(auth_mail)
    app.post("/auth/setup")(auth_setup)
    app.post("/auth/login")(auth_login)
    app.post("/auth/logout")(auth_logout)
    app.post("/auth/change")(auth_change)
    app.post("/auth/recover")(auth_recover)
    app.post("/auth/mailtest")(auth_mailtest)
    app.post("/auth/reset")(auth_reset)
    app.get("/account", response_class=HTMLResponse)(account_page)
