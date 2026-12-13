"""월간 경제 일정 갱신."""
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

from events.earnings import _earn_day
from events.economy import _econ_day
from events.nasdaq_actions import _div_day, _splits
from events.supplement import _refresh_extra

# 날짜별로 받아 쌓는 저장소. 지난 날짜는 한 번만 받고 앞으로의 날짜만 주기적으로 다시 받는다.
# 처음 채울 때 요청이 100번 넘게 나가므로 뒤에서 받고, 화면에는 그때까지 받은 것을 먼저 준다
CAL = {"econ": {}, "earn": {}, "div": {}, "splits": [], "ts": 0.0, "busy": False}


def _refresh_calendar():
    """이번 달 1일부터 5주 뒤까지 채운다. 오늘에 가까운 날짜부터 받는다."""
    try:
        today = datetime.now(timezone.utc).date()
        first, last = today.replace(day=1), today + timedelta(days=35)
        days = [d for d in (first + timedelta(days=i) for i in range((last - first).days + 1)) if d.weekday() < 5]
        fetchers = {"econ": _econ_day, "earn": _earn_day, "div": _div_day}
        jobs = [(kind, d) for d in sorted(days, key=lambda d: abs((d - today).days)) for kind in fetchers
                if d not in CAL[kind] or d >= today - timedelta(days=1)]  # 지난 날짜는 결과가 굳었으니 다시 안 받는다

        def run(job):
            kind, day = job
            try: CAL[kind][day] = fetchers[kind](day)
            except Exception as e: print(f"[market] 달력 {kind} {day} 실패: {e}")

        with ThreadPoolExecutor(max_workers=5) as pool:
            list(pool.map(run, jobs))
        try: CAL["splits"] = _splits(today)
        except Exception as e: print(f"[market] 분할 일정 실패: {e}")
        CAL["ts"] = time.time() if any(CAL[kind] for kind in fetchers) else time.time() - 6 * 3600 + 300  # 하나도 못 받았으면 5분 뒤 다시
        try: _refresh_extra(first, last)  # 배당락·분할 보탬(Massive) — 실제로 부르는 것은 12시간에 한 번
        except Exception as e: print(f"[market] 달력 보탬(Massive) 실패: {type(e).__name__}: {e}")
    finally:
        CAL["busy"] = False
