"""로그인 여부 판정."""
from access_control.bootstrap import state
from access_control.passwords import same
from access_control.policy import COOKIE
from access_control.secrets import _api_token
from access_control.session import session_of

def logged(request):
    s = state()
    token = request.headers.get("x-api-token")
    tok = _api_token()
    if token and tok and same(token, tok): return True
    return bool(s.get("user")) and session_of(s, request.cookies.get(COOKIE)) is not None
