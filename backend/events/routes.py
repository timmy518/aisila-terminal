"""기업 실적·경제 일정 API."""
from datetime import datetime, timezone

from fastapi import APIRouter

from events.earnings import EARNINGS_MIN_CAP
from events.service import calendar_data
from events.weekly import CALENDAR

router = APIRouter()

@router.get("/earnings")
def get_earnings():
    data, today = calendar_data(), datetime.now(timezone.utc).date().isoformat()
    rows = [e for e in data["earnings"] if e["cap"] >= EARNINGS_MIN_CAP and e["date"] >= today]
    return {"rows": sorted(rows, key=lambda r: (r["date"], -r["cap"])), "loading": data["loading"]}


@router.get("/calendar")
def get_calendar():
    return {"events": CALENDAR.get() or []}


@router.get("/calmonth")
def get_calmonth():
    return calendar_data()
