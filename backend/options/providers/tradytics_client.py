"""Tradytics 요청 간격과 연결."""
import re
import threading
import time
from datetime import datetime

import requests

from markets.http import HEADERS
from options.quota import OPT_SRC
from options.values import OptSkip, _i

TRADY = {"lock": threading.Lock(), "last": 0.0}
TRADY_SESSION = requests.Session()  # Tradytics 는 열쇠가 주소(apiKey)에 들어간다 — 다시 시도 없는 따로 된 연결이라 urllib3 의 'Retrying … 주소' 경고 글이 기록에 남지 않는다
TRADY_SESSION.headers.update(HEADERS)


def _reset_label(value):
    """상태 화면에는 날짜나 타임스탬프 형식의 재설정 시각만 허용한다."""
    value = str(value or "").strip()
    if re.fullmatch(r"[0-9]{10}(?:[0-9]{3})?", value):
        return value
    if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}(?:[T ][0-9]{2}:[0-9]{2}(?::[0-9]{2}(?:\.[0-9]{1,9})?)?(?:Z|[+-][0-9]{2}:[0-9]{2})?)?", value):
        try:
            datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return ""
        return value
    return ""


def _trady_get(params):
    """Tradytics 한 번. 무료는 분당 5번이라 부르는 사이 12.5초 — 여러 종목이 겹쳐도 한 줄로 세운다"""
    st = OPT_SRC["tradytics"]
    with TRADY["lock"]:
        wait = TRADY["last"] + 12.5 - time.time()
        if wait > 0: time.sleep(wait)
        TRADY["last"] = time.time()
        st["calls"] += 1
        try: res = TRADY_SESSION.get("https://tradytics.com/api/public/v1/options/chain", params=params, timeout=40)
        except requests.RequestException as e: raise RuntimeError(type(e).__name__) from None  # 오류 글에 열쇠가 든 주소가 들어가지 않게
    if res.headers.get("X-RateLimit-Remaining-Day") is not None:
        st.update(day_left=_i(res.headers.get("X-RateLimit-Remaining-Day")), day_reset=_reset_label(res.headers.get("X-RateLimit-Reset-Day")))
    try: body = res.json()
    except ValueError: body = None
    body = body if isinstance(body, dict) else {}
    err = body.get("error") if isinstance(body.get("error"), dict) else {}
    if res.status_code == 429:
        if err.get("code") == "quota_exceeded" or st.get("day_left") == 0:
            st["pause"] = (time.time() // 86400 + 1) * 86400  # 다음 00:00 UTC
            raise RuntimeError("오늘 50번을 다 씀 — 00:00 UTC(한국 09:00)에 다시")
        raise RuntimeError("분당 한도 (429)")
    if res.status_code in (401, 403):
        st["pause"] = time.time() + 1800
        raise RuntimeError(f"열쇠·권한 문제 (HTTP {res.status_code})")
    if res.status_code == 404: raise OptSkip("그 종목을 안 다룸 (HTTP 404)")
    if res.status_code != 200: raise RuntimeError("HTTP " + str(res.status_code))
    return body
