from cashflow.simulator import simulate
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import HTMLResponse
from typing import Dict, Optional
import yfinance as yf
import pandas as pd
import requests
# from bs4 import BeautifulSoup
import os
import re
import time
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import secret_vault
from version import __version__
from worker_lifecycle import WorkerGroup
from cashflow.models import PortfolioRequest

workers = WorkerGroup()
app = FastAPI(title="Portfolio Cashflow Terminal API", version=__version__, lifespan=workers.lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,  # 로그인 쿠키를 다른 사이트의 요청에 실어 보내지 못하게 (2026-10-14 사이트 전체 로그인과 함께)
    allow_methods=["*"],
    allow_headers=["*"],
)

def _polygon_key() -> str:
    return secret_vault.get_secret("POLYGON_API_KEY")

def get_robust_session():
    session = requests.Session()
    retry = Retry(connect=3, read=3, backoff_factor=0.5, status_forcelist=[500, 502, 503, 504])
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    session.headers.update({
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Accept": "application/json, text/html, */*"
    })
    return session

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

def naver_dividend(ticker_digits: str) -> tuple:
    """네이버 증권 종목 요약에서 (최근 결산 주당배당금, ETF의 최근 1년 분배율 %)을 받는다. 주식은 앞의 값만, ETF는 뒤의 값만 있다"""
    try:
        res = get_robust_session().get(f"https://m.stock.naver.com/api/stock/{ticker_digits}/integration", timeout=5).json()
        number = lambda text: float(re.sub(r'[^0-9.]', '', str(text or '')) or 0.0)
        div = next((number(info.get("value")) for info in res.get("totalInfos") or [] if info.get("code") == "dividend"), 0.0)
        return div, number((res.get("etfKeyIndicator") or {}).get("dividendYieldTtm"))
    except: return 0.0, 0.0

def get_usd_krw_rate() -> float:
    # finance.naver.com 화면은 새 주소(Npay 증권)로 넘어가 값을 읽을 수 없게 됐다. 같은 하나은행 고시 환율을 네이버 증권 API에서 받는다
    try:
        res = get_robust_session().get("https://api.stock.naver.com/marketindex/exchange/FX_USDKRW", timeout=5).json()
        rate = float(res["exchangeInfo"]["closePrice"].replace(',', ''))
        if rate > 0: return rate
    except: pass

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

def get_stock_data_us(ticker: str) -> tuple:
    ticker = ticker.upper().strip()
    price, div = 0.0, 0.0
    session = get_robust_session()

    poly_key = _polygon_key()
    if poly_key:
        try:
            url = f"https://api.polygon.io/v2/aggs/ticker/{ticker}/prev?adjusted=true&apiKey={poly_key}"
            res = session.get(url, timeout=5).json()
            if res.get("results"): price = float(res["results"][0]["c"])
        except: pass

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
        try:
            url = f"https://api.polygon.io/v3/reference/dividends?ticker={ticker}&apiKey={poly_key}"
            res = session.get(url, timeout=5).json()
            if res.get("results"):
                latest = res["results"][0]
                div = float(latest.get("cash_amount", 0)) * float(latest.get("frequency", 4))
        except: pass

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

def get_stock_data_kr(ticker: str) -> tuple:
    ticker_digits = re.sub(r'[^0-9]', '', ticker.strip())
    price, div = 0.0, 0.0
    if not ticker_digits: return price, div
    session = get_robust_session()

    try:
        url = f"https://polling.finance.naver.com/api/realtime/domestic/stock/{ticker_digits}"
        res = session.get(url, timeout=5).json()
        price = float(res['datas'][0]['closePrice'].replace(',', ''))
    except: pass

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

app.add_middleware(GZipMiddleware, minimum_size=1000)  # 뉴스 목록처럼 큰 응답은 압축해서 보낸다

import app_routes
app_routes.install(app, workers)

# 사이트 전체 로그인 (관리자 한 사람만): 이 줄 뒤로는 로그인하지 않은 요청이 어떤 쪽·API에도 닿지 못한다 (/login, /auth/… 만 열려 있다).
# 불러오지 못하면 사이트가 열린 채로 뜨는 것보다 아예 뜨지 않는 편이 낫다 — 그래서 try로 감싸지 않는다.
import auth
auth.install(app)

def read_page(filename: str) -> Optional[str]:
    path = os.path.join(os.path.dirname(__file__), filename)
    if not os.path.exists(path): return None
    with open(path, "r", encoding="utf-8") as f: return f.read()

# 메인은 터미널 셸(terminal.html). 파일이 없으면 기존 현금흐름 화면을 그대로 보여준다
@app.get("/", response_class=HTMLResponse)
async def get_terminal_page():
    return read_page("terminal.html") or read_page("index.html") or "<h1>index.html Not Found</h1>"

@app.get("/cashflow", response_class=HTMLResponse)
async def get_index_page():
    return read_page("index.html") or "<h1>index.html Not Found</h1>"

# 네비 전용 화면 (2026-10-18, 사용자: "네비기능만 저사이트에서 별도 분리가 필요해"): 관제 지도의 길 찾기·안내만 띄운다. 앱(AISiLa 내비)의 '네비' 모드가 연다.

@app.post("/api/simulate")
async def simulate_cashflow(portfolio: PortfolioRequest):
    return simulate(portfolio, get_usd_krw_rate(), get_stock_data_us, get_stock_data_kr)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)