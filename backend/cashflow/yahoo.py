"""현금흐름 Yahoo 가격·배당 자료."""
import time

from cashflow.http import get_robust_session

def yahoo_price_and_dividend(symbol: str) -> tuple:
    """Yahoo 차트 API에서 (현재가, 최근 1년 주당 배당 합계)를 받는다. 못 받으면 (0.0, 0.0)"""
    try:
        res = get_robust_session().get(f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}",
                                       params={"range": "1y", "interval": "1d", "events": "div"}, timeout=5)
        chart = res.json()["chart"]["result"][0]
        if time.time() - (chart["meta"].get("regularMarketTime") or 0) > 14 * 86400: return 0.0, 0.0  # 거래가 끊긴 옛 종목코드 (예: 시장을 옮긴 종목의 이전 코드)
        dividends = (chart.get("events") or {}).get("dividends") or {}
        return float(chart["meta"].get("regularMarketPrice") or 0.0), float(sum(d.get("amount") or 0.0 for d in dividends.values()))
    except: return 0.0, 0.0
