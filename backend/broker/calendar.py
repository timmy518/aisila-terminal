"""토스 미국장 일정 갱신."""
import time

from broker.client import get
from broker.errors import TossError, stamp
from broker.response import iso_ms
from broker.us_state import HOURS, SESS

def sessions():
    """토스 미국 장 운영 시간 — 6시간마다, 또는 알던 구간이 다 지났을 때만 다시 묻는다 (실패하면 1분 뒤)"""
    now, wins = time.time(), SESS["windows"]
    stale = not wins or now - SESS["cal_at"] > 6 * 3600 or now > max(b for _, b, _ in wins) - 60
    if stale and now - SESS["cal_at"] > 60:
        SESS["cal_at"] = now
        try:
            cal, out = get("/api/v1/market-calendar/US") or {}, []
            for k in ("previousBusinessDay", "today", "nextBusinessDay"):
                for name in HOURS:
                    s = (cal.get(k) or {}).get(name) or {}
                    a, b = iso_ms(s.get("startTime")), iso_ms(s.get("endTime"))
                    if a and b: out.append((a / 1000, b / 1000, name))
            SESS["windows"], SESS["error"] = sorted(out), ""
        except TossError as e: SESS["error"] = stamp(e)
    return SESS["windows"]
