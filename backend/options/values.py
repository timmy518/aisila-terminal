"""옵션 숫자·오류 정규화."""
import math

import requests

class OptSkip(Exception):
    """이 출처는 건너뜀 — 열쇠 없음·쉬는 중·그 종목을 안 다룸 (실패로 세지 않는다)"""


def _opt_err(e):
    """바깥에 내보낼 오류 글. requests 오류는 요청 주소(Tradytics 는 열쇠가 든 주소)를 담으므로 종류 이름만"""
    return type(e).__name__ if isinstance(e, requests.RequestException) else str(e)[:160]


def _f(v):
    try:
        x = float(v)
        return x if math.isfinite(x) else None
    except (TypeError, ValueError): return None


def _i(v):
    x = _f(v)
    return int(x) if x is not None else None
