"""지역별 주간 일정."""
from datetime import datetime, timedelta

from regional.calendar_time import KST
from regional.http import get
from regional.memo import memo

FF_WEEK = "https://nfs.faireconomy.media/ff_calendar_thisweek.json"  # 다음 주 파일(nextweek)은 없다 (404, 2026-10-11 확인). 몇 번 연달아 부르면 429를 주므로 30분 붙잡는다
CAL_CCY = {"kr": ("KRW",), "jp": ("JPY",), "cn": ("CNY",), "eu": ("EUR", "GBP", "CHF"), "us": ("USD",)}
WDAY = "월화수목금토일"


def ff_events():
    """이번 주의 일정 (일요일에는 지난 주 파일이 남아 있을 수 있다). 30분 붙잡음"""
    return memo("ff_events", 1800, lambda: get(FF_WEEK, timeout=10).json())


def week_panel(region):
    """그 지역 통화의 중요·보통 일정을 한국 시각으로. 지난 것은 앞에 ✓"""
    now, rows = datetime.now(KST), []
    for e in ff_events():
        if e.get("country") not in CAL_CCY[region] or e.get("impact") not in ("High", "Medium", "Holiday"): continue
        try: at = datetime.fromisoformat(e["date"]).astimezone(KST)
        except Exception: continue
        if at < now - timedelta(hours=12) or at > now + timedelta(days=8): continue
        level = {"High": "중요", "Medium": "보통", "Holiday": "휴일"}[e["impact"]]
        rows.append((at, {"name": f"{'✓ ' if at < now else ''}{WDAY[at.weekday()]} {at:%m/%d %H:%M} {e['title']}", "value": e.get("forecast") or ("휴장" if e["impact"] == "Holiday" else "–"),
                          "chg": f"이전 {e['previous']}" if e.get("previous") else "", "cls": "flat", "note": f"{level} · 한국 시각 · 예상 {e.get('forecast') or '–'} · 이전 {e.get('previous') or '–'}"}))
    rows.sort(key=lambda r: r[0])
    sub = "ForexFactory 주간 일정 · 중요·보통만 · 한국 시각" + (f" · {len(rows)}건" if rows else " · 이번 주에 잡힌 주요 일정이 없습니다")
    return {"kind": "rows", "sub": sub, "rows": [r for _, r in rows]}
