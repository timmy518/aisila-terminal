"""기업 실적 발표 일정."""
import re

from events.nasdaq import _nasdaq

EARNINGS_MIN_CAP = 100e9  # 지도 페이지 목록에는 시가총액 1천억 달러 이상만
CALENDAR_MIN_CAP = 10e9   # 달력에는 100억 달러 이상
EARNINGS_TIME = {"time-pre-market": "장전", "time-after-hours": "장후"}


def _earn_day(day):
    rows = []
    for it in _nasdaq(f"earnings?date={day.isoformat()}").get("rows") or []:
        try: cap = float(re.sub(r"[^0-9.]", "", it.get("marketCap") or "") or 0)
        except ValueError: continue
        if cap < CALENDAR_MIN_CAP: continue
        rows.append({"date": day.isoformat(), "sym": it.get("symbol", ""), "name": it.get("name", ""), "cap": cap,
                     "time": EARNINGS_TIME.get(it.get("time"), ""), "eps": it.get("epsForecast") or ""})
    return sorted(rows, key=lambda r: -r["cap"])
