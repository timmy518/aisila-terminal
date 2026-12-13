"""네이버 원·달러 환율 조회."""
from cashflow.http import get_robust_session


def naver_rate():
    # finance.naver.com 화면은 새 주소(Npay 증권)로 넘어가 값을 읽을 수 없게 됐다. 같은 하나은행 고시 환율을 네이버 증권 API에서 받는다
    try:
        res = get_robust_session().get("https://api.stock.naver.com/marketindex/exchange/FX_USDKRW", timeout=5).json()
        rate = float(res["exchangeInfo"]["closePrice"].replace(',', ''))
        if rate > 0: return rate
    except Exception: pass
    return 0.0
