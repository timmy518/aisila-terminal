"""종목별 분기·연간 실적."""
from research.values import _raw


def earnings_history(d):
    chart = (d.get("earnings") or {}).get("financialsChart") or {}
    quarters, years = ([{"q": str(q.get("date")), "revenue": _raw(q, "revenue"), "earnings": _raw(q, "earnings")} for q in chart.get(key) or []] for key in ("quarterly", "yearly"))
    dates = ((d.get("calendarEvents") or {}).get("earnings") or {}).get("earningsDate") or []
    return quarters, years, dates
