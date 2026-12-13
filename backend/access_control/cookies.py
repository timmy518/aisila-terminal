"""로그인 쿠키 발급."""
import time

from access_control.policy import COOKIE, DAYS
from access_control.request import secure
from access_control.session import sign

def give_cookie(response, request, s):
    user = s["user"]
    response.set_cookie(COOKIE, sign(s, {"id": user["id"], "ver": user["ver"], "exp": int(time.time()) + DAYS * 86400}), max_age=DAYS * 86400, httponly=True, secure=secure(request), samesite="lax", path="/")
    return response
