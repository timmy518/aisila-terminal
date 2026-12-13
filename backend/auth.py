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
from access_control.page import PAGE
import hashlib
import os
import re
import secrets
import time

from fastapi import Body, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse

import secret_vault
from access_control.paths import CODE_FILE
from access_control.policy import COOKIE, DAYS, RE_HOST, RE_MAIL, SMTP_OF
from access_control.state import FAILS, LOCK, MAILS, RESET, TESTS
from access_control.account_file import save
from access_control.secrets import _api_token, setting
from access_control.bootstrap import state
from access_control.passwords import check_new, digest, same
from access_control.user import set_user
from access_control.session import session_of
from access_control.identity import logged
from access_control.request import who
from access_control.responses import say
from access_control.throttle import blocked
from access_control.cookies import give_cookie
from access_control.mail_config import mail_conf
from access_control.mail_errors import masked
from access_control.mail_delivery import send_mail

def install(app):
    try:
        state()
    except secret_vault.VaultError as e:
        print(f"[auth] 보안 키 저장소 잠김(로그인 차단 유지): {e}")

    @app.middleware("http")
    async def guard(request: Request, call_next):
        path = request.url.path
        if path == "/login" or path.startswith("/auth/"): return await call_next(request)
        try:
            s = state()
            token = request.headers.get("x-api-token")
            tok = _api_token()
            if token and tok and same(token, tok): return await call_next(request)
            mine = session_of(s, request.cookies.get(COOKIE)) if s.get("user") else None
        except Exception: return JSONResponse({"detail": "로그인 정보를 읽지 못했습니다. 잠시 뒤에 다시 해 주세요"}, status_code=503)  # 읽지 못하면 열어 주지 않는다
        page = request.method == "GET" and not path.startswith("/api/") and "text/html" in (request.headers.get("accept") or "")
        if mine is None: return RedirectResponse("/login", status_code=302) if page else JSONResponse({"detail": "로그인이 필요합니다"}, status_code=401)
        response = await call_next(request)
        # 쓰는 동안에는 기한이 저절로 늘어난다 — 쪽을 열 때만이 아니라 네비가 부르는 요청에서도, 받은 지 하루가 지났으면 새 쿠키 (10-21: 앱은 한 번 연 쪽에서 오래 머문다)
        if mine["exp"] - time.time() < DAYS * 86400 - 86400: give_cookie(response, request, s)
        return response

    @app.get("/login", response_class=HTMLResponse)
    async def login_page(): return HTMLResponse(PAGE, headers={"Cache-Control": "no-store"})

    @app.get("/auth/state")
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

    @app.post("/auth/mail")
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

    @app.post("/auth/setup")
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

    @app.post("/auth/login")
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

    @app.post("/auth/logout")
    async def auth_logout():
        r = say(True); r.delete_cookie(COOKIE, path="/"); return r

    @app.post("/auth/change")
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

    @app.post("/auth/recover")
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

    @app.post("/auth/mailtest")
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

    @app.post("/auth/reset")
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

    @app.get("/account", response_class=HTMLResponse)
    async def account_page(): return HTMLResponse(PAGE, headers={"Cache-Control": "no-store"})
