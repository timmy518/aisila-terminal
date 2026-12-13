"""국내 주식 조회 순서."""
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

    chart_answered = False
    if price == 0.0 or div == 0.0:  # ETF처럼 네이버에 금액이 없으면 Yahoo 차트 API의 최근 1년 분배금 합계 (코스피 .KS, 없으면 코스닥 .KQ)
        for suffix in ['.KS', '.KQ']:
            chart_price, chart_div = yahoo_price_and_dividend(f"{ticker_digits}{suffix}")
            if chart_price == 0.0: continue
            chart_answered = True
            if price == 0.0: price = chart_price
            if div == 0.0: div = chart_div
            break

    if div == 0.0 and etf_yield > 0: div = price * etf_yield / 100  # Yahoo에 분배금 내역이 없는 ETF는 네이버의 최근 1년 분배율로 환산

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
