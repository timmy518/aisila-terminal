"""환율 공급처 전환."""
import yfinance as yf
# from bs4 import BeautifulSoup

from cashflow.http import get_robust_session
from cashflow.naver_fx import naver_rate
from cashflow.yahoo import yahoo_price_and_dividend

def get_usd_krw_rate() -> float:
    rate = naver_rate()
    if rate > 0: return rate
    rate = yahoo_price_and_dividend("KRW=X")[0]
    if rate > 0: return rate

#     try:
#         res = get_robust_session().get("https://www.google.com/finance/quote/USD-KRW", timeout=5)
#         soup = BeautifulSoup(res.text, 'lxml')
#         p_div = soup.find('div', class_='YMlKec fxKbKc')
#         if p_div: return float(p_div.text.replace(',', ''))
#     except: pass

    try:
        return float(yf.Ticker("USDKRW=X").fast_info.get('lastPrice', 0.0) or 0.0)
    except: return 0.0
