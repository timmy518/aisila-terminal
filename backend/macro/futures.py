"""연방기금 선물 금리 경로."""
import calendar
import math
from datetime import datetime, timezone

from macro.indicators import INDICATOR
from macro.meetings import FOMC_DATES, FOMC_FALLBACK
from macro.rate_odds import _odds, _range_odds
from markets.cache import Cache
from markets.series import _closes
from markets.spark import yahoo_spark

MONTH_CODE = "FGHJKMNQUVXZ"  # 선물 월물 코드 (1월~12월)


def _next_month(y, m):
    return (y + 1, 1) if m == 12 else (y, m + 1)


def load_fomc():
    """연방기금 선물 가격에서 회의별 예상 금리를 계산한다 (CME FedWatch와 같은 원리의 근사치)."""
    today = datetime.now(timezone.utc).date().isoformat()
    meetings = [d for d in (FOMC_DATES.get() or FOMC_FALLBACK) if d >= today][:8]
    if not meetings: return None  # 게시본에 미래 회의일이 없으면 금리 전망과 해당 진단 항목을 생략

    months, ym = [], (int(today[:4]), int(today[5:7]))
    end = _next_month(int(meetings[-1][:4]), int(meetings[-1][5:7]))
    while ym <= end:
        months.append(ym)
        ym = _next_month(*ym)
    symbol = lambda y, m: f"ZQ{MONTH_CODE[m - 1]}{y % 100:02d}.CBT"
    raw = yahoo_spark([symbol(y, m) for y, m in months], "5d", "1d")
    implied = {}  # (연, 월) -> 그 달 평균 금리 예상치 = 100 - 선물 가격
    for y, m in months:
        closes = _closes(raw.get(symbol(y, m), {}))
        if closes: implied[(y, m)] = 100 - closes[-1]

    meeting_months = {(int(d[:4]), int(d[5:7])) for d in meetings}
    path, rate = [], None  # rate: 직전 회의 뒤 금리
    for d in meetings:
        y, m, day = int(d[:4]), int(d[5:7]), int(d[8:10])
        days_in_month, own, following = calendar.monthrange(y, m)[1], implied.get((y, m)), _next_month(y, m)
        if own is None: break
        if following not in meeting_months and following in implied:
            after = implied[following]  # 다음 달에 회의가 없으면 그 달 선물이 곧 회의 뒤 금리
            before = rate if rate is not None else (own * days_in_month - after * (days_in_month - day)) / day
        else:
            if rate is None:  # 첫 회의인데 다음 달에도 회의가 있을 때 (12월 → 1월): 회의 전 금리를 따로 구한다
                prev = (y - 1, 12) if m == 1 else (y, m - 1)
                if prev in implied: rate = implied[prev]  # 직전 달에는 남은 회의가 없으므로 그 달 선물이 곧 회의 전 금리
                else: rate = (INDICATOR.get() or {}).get("effr")  # 직전 달 선물이 이미 만기면 실제 기준금리(FRED)
            if rate is None or days_in_month <= day: break
            before = rate  # 이번 달 선물(월 평균)에서 회의 뒤 금리를 푼다
            after = (own * days_in_month - before * day) / (days_in_month - day)
        path.append({"date": d, "before": before, "after": after})
        rate = after
    if not path: raise RuntimeError("선물 가격으로 금리 경로를 계산하지 못함")
    base = math.floor(path[0]["before"] / 0.25 + 1e-6) * 0.25  # 실효금리는 목표 구간 안에 있으므로 내림하면 구간 하단
    _range_odds(path, base)
    for p in path:  # 회의마다: 지금 금리에서 그 회의 뒤까지 누적으로 얼마나 움직일지를 가까운 두 칸으로 나눈 것
        p["odds"] = _odds(p["after"] - path[0]["before"])
        p["before"], p["after"] = round(p["before"], 3), round(p["after"], 3)
    return {"path": path, "base": [round(base, 2), round(base + 0.25, 2)]}


FOMC = Cache("금리전망", load_fomc, 600)
