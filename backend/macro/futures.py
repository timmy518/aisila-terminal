"""연방기금 선물 금리 경로."""
from macro.rate_path import meeting_path
from macro.implied_rates import monthly_rates
import math
from datetime import datetime, timezone

from macro.meetings import FOMC_DATES, FOMC_FALLBACK
from macro.rate_odds import _odds, _range_odds
from markets.cache import Cache

def load_fomc():
    """연방기금 선물 가격에서 회의별 예상 금리를 계산한다 (CME FedWatch와 같은 원리의 근사치)."""
    today = datetime.now(timezone.utc).date().isoformat()
    meetings = [d for d in (FOMC_DATES.get() or FOMC_FALLBACK) if d >= today][:8]
    if not meetings: return None  # 게시본에 미래 회의일이 없으면 금리 전망과 해당 진단 항목을 생략

    implied = monthly_rates(today, meetings)
    path = meeting_path(meetings, implied)
    base = math.floor(path[0]["before"] / 0.25 + 1e-6) * 0.25  # 실효금리는 목표 구간 안에 있으므로 내림하면 구간 하단
    _range_odds(path, base)
    for p in path:  # 회의마다: 지금 금리에서 그 회의 뒤까지 누적으로 얼마나 움직일지를 가까운 두 칸으로 나눈 것
        p["odds"] = _odds(p["after"] - path[0]["before"])
        p["before"], p["after"] = round(p["before"], 3), round(p["after"], 3)
    return {"path": path, "base": [round(base, 2), round(base + 0.25, 2)]}


FOMC = Cache("금리전망", load_fomc, 600)
