"""실시간 시세 요청 주기."""
from streaming.lifecycle import running
import time

from markets.hours import _kr_hours, _us_hours, _us_regular
from markets.settings import settings
from streaming.google import _google_once
from streaming.naver import _naver_once
from streaming.trades import FH, _emit

POLL = {name: {"thread": None, "state": "쉬는 중", "count": 0, "polls": 0, "fails": 0, "rest": 0.0, "last": {}} for name in ("google", "naver")}


def _poll_gap(name):
    try: gap = float(settings().get(name, 2))
    except (TypeError, ValueError): gap = 2.0
    return 0 if gap <= 0 else max(1.0, gap)


def _poll_run(name, once, is_open, closed_note, is_busy):
    """보는 화면이 있는 동안 once를 되풀이해 새 값을 줄에 넣는다. 실패하면 쉬는 시간을 늘려 가며(5분, 10분, ... 30분) 다시 해 본다"""
    P = POLL[name]
    with running(P):
        while time.time() - FH["seen"] < 60:
            gap, t0 = _poll_gap(name + "_poll_sec") * (1 if is_busy() else 5), time.time()  # 한산한 시간에는 다섯 배 느리게
            if not gap: P["state"] = "꺼 둠"; time.sleep(5); continue
            if t0 < P["rest"]: time.sleep(2); continue
            if not is_open(): P["state"] = closed_note; time.sleep(5); continue
            try:
                rows = once(P)
                _emit(rows)
                P["count"] += len(rows); P["polls"] += 1; P["fails"] = 0; P["state"] = "받는 중"
            except Exception as e:
                P["fails"] += 1
                P["rest"] = time.time() + min(300 * P["fails"], 1800)
                P["state"] = f"쉬는 중 ({type(e).__name__}: {str(e)[:60]})"
                print(f"[market] {name} 시세 조회 실패, {min(5 * P['fails'], 30)}분 쉼: {e}")
            time.sleep(max(0.3, gap - (time.time() - t0)))


POLL["google"]["state"] = "게시용에서 꺼짐"
POLLERS = {"naver": (_naver_once, _kr_hours, "국내 장이 닫혀 쉬는 중", lambda: True)}
