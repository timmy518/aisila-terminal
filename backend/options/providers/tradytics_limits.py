"""Tradytics 분당·일일 한도 처리."""
import time

from options.values import OptSkip


def check_limits(status, body, st):
    err = body.get("error") if isinstance(body.get("error"), dict) else {}
    if status == 429:
        if err.get("code") == "quota_exceeded" or st.get("day_left") == 0:
            st["pause"] = (time.time() // 86400 + 1) * 86400  # 다음 00:00 UTC
            raise RuntimeError("오늘 50번을 다 씀 — 00:00 UTC(한국 09:00)에 다시")
        raise RuntimeError("분당 한도 (429)")
    if status in (401, 403):
        st["pause"] = time.time() + 1800
        raise RuntimeError(f"열쇠·권한 문제 (HTTP {status})")
    if status == 404: raise OptSkip("그 종목을 안 다룸 (HTTP 404)")
    if status != 200: raise RuntimeError("HTTP " + str(status))
