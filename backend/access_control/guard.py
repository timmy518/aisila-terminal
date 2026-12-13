"""로그인 확인 미들웨어."""
import time

from fastapi import Request
from fastapi.responses import JSONResponse, RedirectResponse

from access_control.bootstrap import state
from access_control.cookies import give_cookie
from access_control.passwords import same
from access_control.policy import COOKIE, DAYS
from access_control.secrets import _api_token
from access_control.session import session_of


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
