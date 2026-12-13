"""국내 주식 조회 순서."""
from cashflow.kr_chart import fill_chart_data
import re

import yfinance as yf
# from bs4 import BeautifulSoup

from cashflow.http import get_robust_session
from cashflow.naver_dividends import naver_dividend
from cashflow.naver_price import naver_price
from cashflow.yahoo import yahoo_price_and_dividend

def get_stock_data_kr(ticker: str) -> tuple:
    ticker_digits = re.sub(r'[^0-9]', '', ticker.strip())
    price, div = 0.0, 0.0
    if not ticker_digits: return price, div
    session = get_robust_session()

    price = naver_price(session, ticker_digits)
#     if price == 0.0:
#         try:
#             res = session.get(f"https://finance.naver.com/item/main.naver?code={ticker_digits}", timeout=5)
#             soup = BeautifulSoup(res.text, 'lxml')
#             today_div = soup.find('div', class_='today')
#             price = float(today_div.find('span', class_='blind').text.replace(',', ''))
#         except: pass

    # finance.naver.com 종목 화면도 새 주소로 넘어가 주당배당금 표를 읽을 수 없게 됐다. 같은 값을 네이버 증권 API에서 받는다
    div, etf_yield = naver_dividend(ticker_digits)

    price, div, chart_answered = fill_chart_data(ticker_digits, price, div, etf_yield, yahoo_price_and_dividend)
    if div == 0.0 and not chart_answered:
        for suffix in ['.KS', '.KQ']:
            try:
                hist = yf.Ticker(f"{ticker_digits}{suffix}").history(period="1y")
                if not hist.empty and 'Dividends' in hist.columns:
                    total_div = float(hist['Dividends'].sum())
                    if total_div > 0: 
                        div = total_div
                        break
            except: continue

    return price, div
