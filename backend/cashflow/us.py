"""미국 주식 조회 순서."""
import yfinance as yf
# from bs4 import BeautifulSoup

from cashflow.http import get_robust_session
from cashflow.polygon import _polygon_key, annual_dividend, previous_close
from cashflow.yahoo import yahoo_price_and_dividend

def get_stock_data_us(ticker: str) -> tuple:
    ticker = ticker.upper().strip()
    price, div = 0.0, 0.0
    session = get_robust_session()

    poly_key = _polygon_key()
    if poly_key:
        price = previous_close(session, ticker, poly_key)
    # 현재가와 최근 1년 배당을 Yahoo 차트 API에서 한 번에 받는다 (Yahoo는 BRK.B를 BRK-B로 쓴다). 아래 경로들은 이게 실패했을 때만 쓰인다
    chart_price, chart_div = yahoo_price_and_dividend(ticker.replace('.', '-'))
    if price == 0.0: price = chart_price

#     if price == 0.0:
#         try:
#             res = session.get(f"https://finance.yahoo.com/quote/{ticker}", timeout=5)
#             soup = BeautifulSoup(res.text, 'lxml')
#             streamer = soup.find('fin-streamer', {'data-symbol': ticker, 'data-field': 'regularMarketPrice'})
#             if streamer and streamer.get('value'): price = float(streamer['value'])
#         except: pass

    if price == 0.0:
        try: price = float(yf.Ticker(ticker).fast_info.get('lastPrice', 0.0))
        except: pass

    if poly_key:
        div = annual_dividend(session, ticker, poly_key)
    if div == 0.0: div = chart_div

    if div == 0.0 and chart_price == 0.0:  # Yahoo 차트가 응답했는데 배당이 없으면 무배당 종목이다. 응답이 없었을 때만 yfinance로 다시 묻는다
        try:
            stock = yf.Ticker(ticker)
            hist = stock.history(period="1y")
            if not hist.empty and 'Dividends' in hist.columns:
                total_div = float(hist['Dividends'].sum())
                if total_div > 0: div = total_div
            if div == 0.0:
                div_rate = stock.info.get('dividendRate') or stock.info.get('trailingAnnualDividendRate')
                if div_rate: div = float(div_rate)
        except: pass

    return price, div
