"""연방기금 선물 금리 경로."""
from macro.forecast_summary import summarize_path
from macro.rate_path import meeting_path
from macro.implied_rates import monthly_rates
from datetime import datetime, timezone

from macro.meetings import FOMC_DATES, FOMC_FALLBACK
from markets.cache import Cache

def load_fomc():
    """연방기금 선물 가격에서 회의별 예상 금리를 계산한다 (CME FedWatch와 같은 원리의 근사치)."""
    today = datetime.now(timezone.utc).date().isoformat()
    meetings = [d for d in (FOMC_DATES.get() or FOMC_FALLBACK) if d >= today][:8]
    if not meetings: return None  # 게시본에 미래 회의일이 없으면 금리 전망과 해당 진단 항목을 생략

    implied = monthly_rates(today, meetings)
    path = meeting_path(meetings, implied)
    return summarize_path(path)


FOMC = Cache("금리전망", load_fomc, 600)
