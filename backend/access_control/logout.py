"""계정 로그아웃 경로."""
from access_control.policy import COOKIE
from access_control.responses import say


async def auth_logout():
    r = say(True); r.delete_cookie(COOKIE, path="/"); return r
