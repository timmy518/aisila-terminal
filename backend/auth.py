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
import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import smtplib
import threading
import time
from email.message import EmailMessage

from fastapi import Body, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse

import secret_vault

BASE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.getenv("TERMINAL_DATA_DIR") or os.path.join(BASE, "data")
AUTH_FILE, CODE_FILE, SETTINGS_FILE = os.path.join(DATA_DIR, "auth.json"), os.path.join(DATA_DIR, "auth_setup_code.txt"), os.path.join(DATA_DIR, "settings.json")
COOKIE, DAYS, ITER = "aisila_sid", 365, 310_000  # 로그인은 마지막으로 쓴 날부터 DAYS일 (2026-10-21 사용자 "로그인 유지되게" — 30일 → 365일, 쓰는 동안 하루 한 번 늘림)
OPEN = ("/login", "/auth/")  # 로그인 없이 닿는 주소의 앞머리
RE_ID = re.compile(r"^[A-Za-z0-9_.@-]{3,32}$")
RE_MAIL, RE_HOST = re.compile(r"^[^@\s]{1,64}@[A-Za-z0-9.-]{1,250}\.[A-Za-z]{2,}$"), re.compile(r"^[A-Za-z0-9.-]{1,255}$")
SMTP_OF = {"gmail.com": ("smtp.gmail.com", 587), "naver.com": ("smtp.naver.com", 587), "daum.net": ("smtp.daum.net", 465), "hanmail.net": ("smtp.daum.net", 465), "kakao.com": ("smtp.kakao.com", 465)}  # 보내는 주소의 뒷부분 -> 메일 서버와 포트
LOCK = threading.Lock()
FAILS, MAILS, TESTS, RESET = {}, [], [], {}  # 틀린 로그인: 주소 -> [시각…] · 보낸 확인 메일의 시각들 · 보낸 시험 메일의 시각들 · 지금 살아 있는 재설정 코드
SEEN = {"stamp": None, "text": "{}"}  # auth.json을 요청마다 다시 읽지 않게 (바뀐 때만)


def load():
    """파일이 없으면 빈 것. 있는데 읽지 못하면(잠깐 잠김·깨짐) 오류를 그대로 낸다 — 빈 것으로 여기면 계정을 새로 써 버리게 된다"""
    try: st = os.stat(AUTH_FILE)
    except FileNotFoundError: return {}
    stamp = (st.st_mtime_ns, st.st_size)
    if SEEN["stamp"] != stamp:
        with open(AUTH_FILE, "r", encoding="utf-8") as f: text = f.read()
        if not isinstance(json.loads(text), dict): raise ValueError("auth.json")
        SEEN["text"], SEEN["stamp"] = text, stamp
    return json.loads(SEEN["text"])


def save(state):
    os.makedirs(DATA_DIR, exist_ok=True)
    tmp = AUTH_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f: json.dump(state, f, ensure_ascii=False, indent=1)
    os.replace(tmp, AUTH_FILE)


def _session_secret():
    return secret_vault.get_secret("auth.secret", strict=True)


def _api_token():
    return secret_vault.get_secret("auth.api_token", strict=True)


def state():
    """서명 열쇠와 스크립트용 표가 없으면 암호화 볼트에 만들어 둔다. 계정이 없으면 설정 코드 파일도 만든다"""
    s = load()
    if _session_secret() and _api_token() and s.get("user"): return s
    with LOCK:
        s = load()
        need = {}
        if not _session_secret(): need["auth.secret"] = secrets.token_hex(32)
        if not _api_token(): need["auth.api_token"] = secrets.token_hex(24)
        if need: secret_vault.set_many(need)
        if not s.get("user") and not os.path.exists(CODE_FILE):
            os.makedirs(DATA_DIR, exist_ok=True)
            with open(CODE_FILE, "w", encoding="utf-8") as f: f.write(secrets.token_hex(4) + "\n")
        return s


def same(a, b): return hmac.compare_digest(str(a).encode("utf-8"), str(b).encode("utf-8"))  # 글자 그대로 견주면 한글이 섞인 값에서 오류가 난다
def digest(password, salt): return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), ITER).hex()
def setting(name):
    if secret_vault.is_secret_key(name):
        return secret_vault.get_secret(name)
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f: return str(json.load(f).get(name) or "").strip()
    except Exception: return ""


def sign(s, payload):
    raw = base64.urlsafe_b64encode(json.dumps(payload, separators=(",", ":")).encode()).decode().rstrip("=")
    return raw + "." + hmac.new(bytes.fromhex(_session_secret()), raw.encode(), hashlib.sha256).hexdigest()


def session_of(s, token):
    """쿠키가 맞으면 그 내용을. 서명이 다르거나, 기한이 지났거나, 계정이 바뀐 뒤의 옛 쿠키면 None"""
    try:
        raw, mac = str(token or "").split(".", 1)
        sec = _session_secret()
        if not sec or not hmac.compare_digest(mac, hmac.new(bytes.fromhex(sec), raw.encode(), hashlib.sha256).hexdigest()): return None
        p = json.loads(base64.urlsafe_b64decode(raw + "=" * (-len(raw) % 4)))
        user = s.get("user") or {}
        return p if p.get("exp", 0) > time.time() and p.get("ver") == user.get("ver") and p.get("id") == user.get("id") else None
    except Exception: return None


def logged(request):
    s = state()
    token = request.headers.get("x-api-token")
    tok = _api_token()
    if token and tok and same(token, tok): return True
    return bool(s.get("user")) and session_of(s, request.cookies.get(COOKIE)) is not None


def who(request):
    """잠금의 기준이 되는 주소. X-Forwarded-For의 앞쪽은 방문자가 지어 보낼 수 있으므로, 우리 쪽 문지기(역방향 프록시)가 덧붙인 마지막 값을 쓴다"""
    hops = [p.strip() for p in (request.headers.get("x-forwarded-for") or "").split(",") if p.strip()]
    return hops[-1] if hops else (request.client.host if request.client else "?")


def secure(request): return (request.headers.get("x-forwarded-proto") or request.url.scheme) == "https"
def say(ok, note="", code=200, **more): return JSONResponse({"ok": ok, "note": note, **more}, status_code=code)


def blocked(ip):
    now = time.time()
    with LOCK:
        for k in list(FAILS):
            FAILS[k] = [t for t in FAILS[k] if now - t < 600]
            if not FAILS[k]: del FAILS[k]
        mine, everyone = FAILS.get(ip, []), sum(len(v) for v in FAILS.values())
        if len(mine) >= 5 and now - mine[-1] < 300: return int(300 - (now - mine[-1]))
        if everyone >= 30 and now - max(max(v) for v in FAILS.values()) < 300: return 300
    return 0


def give_cookie(response, request, s):
    user = s["user"]
    response.set_cookie(COOKIE, sign(s, {"id": user["id"], "ver": user["ver"], "exp": int(time.time()) + DAYS * 86400}), max_age=DAYS * 86400, httponly=True, secure=secure(request), samesite="lax", path="/")
    return response


def check_new(uid, pw):
    if not RE_ID.match(uid or ""): return "아이디는 영문·숫자와 _ . - @ 로 3~32자"
    if len(pw or "") < 8 or len(pw) > 128: return "비밀번호는 8자 이상"
    return ""


def set_user(s, uid, pw):
    salt = secrets.token_hex(16)
    s["user"] = {"id": uid, "salt": salt, "hash": digest(pw, salt), "iter": ITER, "ver": secrets.token_hex(8), "at": time.strftime("%Y-%m-%d %H:%M:%S")}
    save(s)


def mail_conf():
    """메일 설정. 계정 관리 화면에서 넣은 것(auth.json 의 mail + 볼트의 auth.mail_pass)이 먼저, 없으면 볼트·settings.json 의 mail_*"""
    m = load().get("mail") or {}
    screen = bool(str(m.get("user") or "").strip())  # 화면에서 넣은 것이 있으면 그것만 쓴다 (settings.json 의 값과 섞지 않는다 — 받을 주소를 비운 것이 옛 주소로 가면 안 된다)
    pick = lambda key, old: str(m.get(key) or "").strip() if screen else setting(old)
    user, raw = pick("user", "mail_user"), {"to": pick("to", "mail_to"), "host": pick("host", "mail_smtp_host"), "port": pick("port", "mail_smtp_port")}
    host, port = SMTP_OF.get(user.rpartition("@")[2].lower(), ("smtp.gmail.com", 587))
    try: port = int(raw["port"] or port)
    except ValueError: pass
    mp = secret_vault.get_secret("auth.mail_pass") if screen else setting("mail_pass")
    return {"user": user, "pass": mp, "to": raw["to"] or user, "host": raw["host"] or host, "port": port, "raw": raw}


def send_mail(subject, text):
    c = mail_conf()
    if not c["user"] or not c["pass"]: return "메일 설정이 아직 없습니다. 로그인한 뒤 계정 관리에서 메일 설정을 먼저 해 주세요"
    msg = EmailMessage(); msg["Subject"], msg["From"], msg["To"] = subject, c["user"], c["to"]; msg.set_content(text)
    try:
        if c["port"] == 465:  # 처음부터 암호화한 연결
            with smtplib.SMTP_SSL(c["host"], c["port"], timeout=25) as smtp: smtp.login(c["user"], c["pass"]); smtp.send_message(msg)
        else:
            with smtplib.SMTP(c["host"], c["port"], timeout=25) as smtp: smtp.starttls(); smtp.login(c["user"], c["pass"]); smtp.send_message(msg)
    except smtplib.SMTPAuthenticationError as e: return refused(c, e)
    except Exception as e: return f"메일을 보내지 못했습니다 ({type(e).__name__}). 메일 서버 {c['host']}:{c['port']} 에 닿지 못했거나 거절당했습니다"
    return ""


def refused(c, e):
    """메일 서버가 로그인을 거절했을 때: 서버의 답(번호와 짧은 글)과 그 메일에 맞는 도움말. 비밀번호는 싣지 않는다"""
    raw = e.smtp_error if isinstance(e.smtp_error, bytes) else str(e.smtp_error or "").encode("utf-8", "replace")
    said = " ".join(raw.decode("ascii", "replace").split())[:160]
    head = f"메일 서버가 로그인을 받아 주지 않았습니다 (서버의 답: {e.smtp_code} {said})."
    if c["host"] == "smtp.gmail.com":
        if e.smtp_code == 534 or "Application-specific" in said: return head + " 구글이 앱 비밀번호를 요구합니다 — 평소 구글 비밀번호가 아니라 앱 비밀번호 16자리를 넣어 주세요."
        return head + " 보내는 주소와 앱 비밀번호가 맞지 않습니다. 앱 비밀번호는 보내는 주소와 같은 구글 계정에서 만든 것이어야 하고, 만들 때 한 번만 보여 줍니다 — 헷갈리면 새로 만들어 넣어 보세요."
    if c["host"] == "smtp.naver.com": return head + " 네이버 메일 → 환경설정 → POP3/IMAP 설정에서 'IMAP/SMTP 사용'을 '사용함'으로 바꾸고, 2단계 인증을 쓰면 애플리케이션 비밀번호를 넣어 주세요."
    return head + " 보내는 주소와 앱 비밀번호(또는 메일 비밀번호)를 확인해 주세요."


def masked(addr):
    name, _, host = addr.partition("@")
    return (name[:2] + "*" * max(1, len(name) - 2) + "@" + host) if host else ""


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


PAGE = """<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>AISiLa Terminal — 로그인</title>
<style>
:root{color-scheme:dark}body{margin:0;min-height:100vh;display:flex;padding:16px 0;box-sizing:border-box;background:#0a0a0a;color:#ddd;font:14px/1.6 'Consolas','Malgun Gothic',monospace}
main{width:min(380px,92vw);margin:auto;border:1px solid #333;background:#111;padding:18px}a{color:#ffb000}details{margin-top:10px;font-size:12px;color:#aaa}summary{cursor:pointer}h2{margin:0;font-size:13px;font-weight:normal;color:#ffb000}h1{margin:0 0 2px;font-size:16px;font-weight:normal;color:#ffb000}p{margin:6px 0;color:#999;font-size:12px}
label{display:block;margin-top:10px;font-size:12px;color:#aaa}input{width:100%;box-sizing:border-box;margin-top:3px;padding:7px 8px;background:#000;border:1px solid #444;color:#fff;font:inherit;outline:none}input:focus{border-color:#ffb000}
button{margin-top:12px;padding:7px 12px;background:#ffb000;border:0;color:#000;font:inherit;cursor:pointer}button.sub{background:none;border:1px solid #444;color:#ccc}button:disabled{opacity:.5;cursor:default}
#msg{min-height:20px;margin-top:10px;font-size:12px;color:#ff6b6b}#msg.ok{color:#7CFC00}section[hidden]{display:none}.row{display:flex;gap:8px;flex-wrap:wrap}hr{border:0;border-top:1px solid #2a2a2a;margin:16px 0 4px}
</style></head><body><main>
<h1>AISiLa Terminal</h1><p id="lead"></p>
<section id="s-login" hidden><form id="f-login"><label>아이디<input name="id" autocomplete="username" required></label><label>비밀번호<input name="pw" type="password" autocomplete="current-password" required></label>
<div class="row"><button>로그인</button><button type="button" class="sub" data-go="forgot">비밀번호를 잊었을 때</button></div></form></section>
<section id="s-setup" hidden><form id="f-setup"><p>처음 쓰는 것이라 관리자 계정을 만듭니다. 설정 코드는 서버(NAS)의 <b>data/auth_setup_code.txt</b> 파일에 적혀 있습니다 — 그 폴더를 볼 수 있는 사람만 계정을 만들 수 있게 하려는 것입니다.</p>
<label>설정 코드<input name="code" autocomplete="off" required></label><label>아이디 (영문·숫자 3~32자)<input name="id" autocomplete="username" required></label><label>비밀번호 (8자 이상)<input name="pw" type="password" autocomplete="new-password" required></label><label>비밀번호 한 번 더<input name="pw2" type="password" autocomplete="new-password" required></label>
<button>계정 만들기</button></form></section>
<section id="s-forgot" hidden><p id="forgot-note"></p><div class="row"><button type="button" id="b-mail">아이디와 1회용 코드를 메일로 받기</button><button type="button" class="sub" data-go="login">돌아가기</button></div>
<form id="f-reset"><hr><label>메일로 받은 1회용 코드<input name="code" inputmode="numeric" autocomplete="one-time-code" required></label><label>새 비밀번호 (8자 이상)<input name="pw" type="password" autocomplete="new-password" required></label><label>새 비밀번호 한 번 더<input name="pw2" type="password" autocomplete="new-password" required></label><button>새 비밀번호로 바꾸기</button></form></section>
<section id="s-account" hidden><form id="f-change"><p>아이디나 비밀번호를 바꿉니다. 바꾸면 다른 기기에서는 다시 로그인해야 합니다. 비밀번호 칸을 비우면 아이디만 바뀝니다.</p>
<label>지금 비밀번호<input name="pw_now" type="password" autocomplete="current-password" required></label><label>아이디<input name="id" autocomplete="username" required></label><label>새 비밀번호 (바꿀 때만, 8자 이상)<input name="pw" type="password" autocomplete="new-password"></label><label>새 비밀번호 한 번 더<input name="pw2" type="password" autocomplete="new-password"></label>
<div class="row"><button>바꾸기</button><button type="button" class="sub" id="b-out">로그아웃</button><button type="button" class="sub" id="b-home">터미널로</button></div></form>
<hr><form id="f-mail"><h2>메일 설정 (비밀번호를 잊었을 때 쓰는 것)</h2><p id="mail-note"></p>
<label>보내는 메일 주소 (지메일·네이버 등 본인 계정)<input name="user" type="email" autocomplete="off"></label><label>그 메일 계정의 앱 비밀번호 (지메일: 영문 16자)<input name="pass" type="password" autocomplete="new-password"></label><label>받을 주소 (비우면 보내는 주소로 받습니다)<input name="to" type="email" autocomplete="off"></label>
<details><summary>메일 서버를 직접 정하기 (보통은 비워 둡니다)</summary><label>서버 (비우면 보내는 주소에 맞춰 고릅니다)<input name="host" autocomplete="off"></label><label>포트 (비우면 587, 다음·카카오는 465)<input name="port" inputmode="numeric" autocomplete="off"></label></details>
<label>이 사이트(AISiLa Terminal) 로그인 비밀번호 — 본인 확인용, 메일 비밀번호가 아닙니다<input name="pw_now" type="password" autocomplete="current-password" required></label>
<div class="row"><button>메일 설정 저장</button><button type="button" class="sub" id="b-test">메일 시험 보내기</button></div>
<p>지메일: 구글 계정에서 2단계 인증을 켠 뒤 <a href="https://myaccount.google.com/apppasswords" target="_blank" rel="noopener">앱 비밀번호</a>를 만들어 그 16자리를 넣습니다 (평소 비밀번호로는 보낼 수 없습니다).<br>네이버: 메일 환경설정에서 'POP3/SMTP 사용'을 켜고, 2단계 인증을 쓰면 '애플리케이션 비밀번호'를 넣습니다.</p></form></section>
<div id="msg"></div></main>
<script>
const $=(s)=>document.querySelector(s),msg=(t,ok)=>{const m=$('#msg');m.textContent=t||'';m.className=ok?'ok':'';if(t)m.scrollIntoView({block:'nearest'});};
const post=async(u,b)=>{const r=await fetch(u,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b||{})});let j={};try{j=await r.json();}catch(e){}return j;};
const vals=(f)=>Object.fromEntries(new FormData(f).entries());
let st={};
function show(name){['login','setup','forgot','account'].forEach((n)=>{$('#s-'+n).hidden=n!==name;});msg('');
 $('#lead').textContent=name==='setup'?'관리자 계정 만들기':name==='forgot'?'비밀번호를 잊었을 때':name==='account'?'계정 관리':'로그인해야 볼 수 있습니다';
 if(name==='forgot')$('#forgot-note').textContent=st.mail?'정해 둔 주소로 아이디와 1회용 코드를 보냅니다. 비밀번호는 서버에 저장돼 있지 않아 보낼 수 없고, 받은 코드로 새 비밀번호를 정합니다.':'메일 설정이 아직 없습니다. 로그인한 뒤 계정 관리에서 메일 설정을 해 두어야 메일을 받을 수 있습니다.';
 if(name==='account'){if(st.id)$('#f-change').elements.id.value=st.id;mailForm();}}
function mailForm(){const f=$('#f-mail').elements,m=st.mail_form||{};f.user.value=m.user||'';f.to.value=m.to||'';f.host.value=m.host||'';f.port.value=m.port||'';$('#f-mail details').open=!!(m.host||m.port);f.pass.value='';f.pass.placeholder=m.has_pass?'넣어 둔 것이 있습니다 — 바꿀 때만 적으세요':'';
 $('#mail-note').textContent=st.mail?`지금 받을 주소: ${st.mail_to} · 보내는 서버: ${m.server||''}. 잊기 전에 메일이 실제로 오는지 한 번 시험해 두세요.`:'아직 메일 설정이 없습니다. 아래 칸을 채우고 저장하면, 로그인 화면의 "비밀번호를 잊었을 때"에서 아이디와 1회용 코드를 메일로 받을 수 있습니다.';$('#b-test').disabled=!st.mail;}
async function start(){st=await (await fetch('/auth/state',{cache:'no-store'})).json();
 if(location.pathname==='/account'&&st.logged)return show('account');
 if(st.logged&&location.pathname==='/login'){location.replace('/');return;}
 show(st.account?'login':'setup');}
document.addEventListener('click',(e)=>{const g=e.target.dataset.go;if(g)show(g);});
$('#f-login').onsubmit=async(e)=>{e.preventDefault();const r=await post('/auth/login',vals(e.target));if(r.ok)location.replace('/');else msg(r.note||'로그인하지 못했습니다');};
$('#f-setup').onsubmit=async(e)=>{e.preventDefault();const v=vals(e.target);if(v.pw!==v.pw2)return msg('비밀번호 두 칸이 다릅니다');const r=await post('/auth/setup',v);if(r.ok)location.replace('/');else msg(r.note||'만들지 못했습니다');};
$('#b-mail').onclick=async(e)=>{e.target.disabled=true;const r=await post('/auth/recover');msg(r.note||(r.ok?'보냈습니다':'보내지 못했습니다'),r.ok);setTimeout(()=>{e.target.disabled=false;},5000);};
$('#f-reset').onsubmit=async(e)=>{e.preventDefault();const v=vals(e.target);if(v.pw!==v.pw2)return msg('비밀번호 두 칸이 다릅니다');const r=await post('/auth/reset',v);if(r.ok)location.replace('/');else msg(r.note||'바꾸지 못했습니다');};
$('#f-change').onsubmit=async(e)=>{e.preventDefault();const v=vals(e.target);if(v.pw!==v.pw2)return msg('새 비밀번호 두 칸이 다릅니다');const r=await post('/auth/change',v);msg(r.note||(r.ok?'바꿨습니다':'바꾸지 못했습니다'),r.ok);if(r.ok){e.target.elements.pw_now.value=e.target.elements.pw.value=e.target.elements.pw2.value='';st.id=v.id;}};
$('#f-mail').onsubmit=async(e)=>{e.preventDefault();const r=await post('/auth/mail',vals(e.target));if(r.ok){st=await (await fetch('/auth/state',{cache:'no-store'})).json();mailForm();e.target.elements.pw_now.value='';}msg(r.note||(r.ok?'저장했습니다':'저장하지 못했습니다'),r.ok);};
$('#b-test').onclick=async(e)=>{e.target.disabled=true;msg('보내는 중…',true);const r=await post('/auth/mailtest');msg(r.note||(r.ok?'보냈습니다':'보내지 못했습니다'),r.ok);setTimeout(()=>{e.target.disabled=false;},5000);};
$('#b-out').onclick=async()=>{await post('/auth/logout');location.replace('/login');};$('#b-home').onclick=()=>{location.href='/';};
start();
</script></body></html>"""
