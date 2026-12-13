"""MarketData 옵션 오류별 대기."""
import time
from datetime import datetime

from markets.hours import KST
from options.values import OptSkip


def raise_error(status, body, st, nxt):
    if status == 429:
        st["pause"] = st["reset"] if (st.get("reset") or 0) > time.time() else nxt
        raise RuntimeError("오늘 크레딧을 다 씀 — 미 동부 9:30(한국 " + datetime.fromtimestamp(st["pause"], KST).strftime("%H:%M") + ")에 다시")
    if status in (401, 403):
        st["pause"] = time.time() + 1800
        raise RuntimeError(f"열쇠가 맞지 않음 (HTTP {status})")
    if body.get("s") == "no_data" or status == 404: raise OptSkip(f"그 종목 옵션 없음 (HTTP {status})")
    raise RuntimeError(f"HTTP {status}")
