"""현금흐름 네이버 배당 자료."""
import re

from cashflow.http import get_robust_session

def naver_dividend(ticker_digits: str) -> tuple:
    """네이버 증권 종목 요약에서 (최근 결산 주당배당금, ETF의 최근 1년 분배율 %)을 받는다. 주식은 앞의 값만, ETF는 뒤의 값만 있다"""
    try:
        res = get_robust_session().get(f"https://m.stock.naver.com/api/stock/{ticker_digits}/integration", timeout=5).json()
        number = lambda text: float(re.sub(r'[^0-9.]', '', str(text or '')) or 0.0)
        div = next((number(info.get("value")) for info in res.get("totalInfos") or [] if info.get("code") == "dividend"), 0.0)
        return div, number((res.get("etfKeyIndicator") or {}).get("dividendYieldTtm"))
    except: return 0.0, 0.0
