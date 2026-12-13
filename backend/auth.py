"""사이트 전체 로그인 (관리자 한 사람만) — 2026-10-14. 표준 라이브러리만 쓴다.

main.py가 `auth.install(app)` 한 줄로 붙인다. 그 뒤로는 로그인하지 않은 요청이 어떤 쪽·API에도 닿지 못한다 (/login 과 /auth/… 만 열려 있다).
  - 계정이 아직 없으면 로그인 쪽에서 만든다. 아무나 먼저 만들지 못하게, 서버가 data/auth_setup_code.txt 에 적어 둔 설정 코드(NAS 폴더를 볼 수 있는 사람만 안다)를 같이 넣어야 한다.
  - 비밀번호는 저장하지 않는다. 소금을 친 PBKDF2-SHA256 값만 data/auth.json 에 둔다 → 서버도 비밀번호를 알 수 없다.
    그래서 '잊었을 때'는 비밀번호를 메일로 보내는 대신, 정해 둔 주소로 아이디와 1회용 코드(15분)를 보내고 그 코드로 새 비밀번호를 정하게 한다.
  - 로그인하면 서명한 쿠키(30일)를 준다. 아이디·비밀번호를 바꾸면 그 전에 받은 쿠키는 모두 못 쓰게 된다.
  - 틀린 로그인이 이어지면 잠깐 잠근다 (한 주소에서 10분에 5번 → 5분, 전체 10분에 30번 → 5분).
  - 스크립트(내 PC의 점검·수집 도구)는 data/auth.json 의 api_token 을 X-Api-Token 머리말로 보낸다 — NAS 폴더를 읽을 수 있는 곳에서만 알 수 있다.
메일: 계정 관리 화면에서 넣는다 → data/auth.json 의 mail (user 보내는 주소 · pass 그 계정의 앱 비밀번호 · to 받을 주소, 비우면 보내는 주소 · host · port, 비우면 주소에 맞춰 고른다).
      화면에서 넣은 것이 없으면 data/settings.json 의 mail_user · mail_pass · mail_to · mail_smtp_host · mail_smtp_port (손으로 적은 것)를 쓴다.
오류 글에는 비밀번호·코드·열쇠를 싣지 않는다."""
from access_control.reset import auth_reset
from access_control.mail_test import auth_mailtest
from access_control.recover import auth_recover
from access_control.change import auth_change
from access_control.logout import auth_logout
from access_control.login import auth_login
from access_control.setup import auth_setup
from access_control.mail_settings import auth_mail
from access_control.session_info import auth_state
from access_control.login_page import login_page
from access_control.guard import guard
from access_control.page import PAGE

from fastapi.responses import HTMLResponse

import secret_vault
from access_control.secrets import _api_token
from access_control.bootstrap import state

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

    @app.get("/account", response_class=HTMLResponse)
    async def account_page(): return HTMLResponse(PAGE, headers={"Cache-Control": "no-store"})
