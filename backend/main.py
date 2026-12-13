from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from typing import List, Dict, Optional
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

app = FastAPI(title="Portfolio Cashflow Terminal API", version=__version__)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,  # 로그인 쿠키를 다른 사이트의 요청에 실어 보내지 못하게 (2026-10-14 사이트 전체 로그인과 함께)
    allow_methods=["*"],
    allow_headers=["*"],
)

class ManualAsset(BaseModel):
    asset_type: str
    name: str
    principal: float
    annual_rate: float
    payment_frequency: int
    interest_type: str = "simple"
    apply_tax: bool = False
    apply_health: bool = True

class StockAsset(BaseModel):
    ticker: str
    shares: float
    market: str
    apply_tax: bool = False
    apply_health: bool = True

class PortfolioRequest(BaseModel):
    manual_assets: List[ManualAsset]
    stocks: List[StockAsset]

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

# 시장 대시보드 API. 여기서 오류가 나도 현금흐름 기능은 그대로 동작하도록 분리
try:
    from market import router as market_router
    app.include_router(market_router)
except Exception as e:
    print(f"[market] 모듈 로딩 실패: {e}")

# Yahoo 실시간 시세 대신 받기: 브라우저가 Yahoo 스트림에 직접 못 붙을 때만 화면이 부른다 (yahoo_relay.py, 2026-10-27). 못 불러와도 다른 기능은 그대로
try:
    import yahoo_relay
    app.include_router(yahoo_relay.router)
except Exception as e:
    print(f"[yahoo_relay] 모듈 로딩 실패: {e}")

# 토스증권 Open API: 열쇠 넣는 칸 · 연결 시험 · 묶음별 호출 한도 지키기 (toss.py, 2026-10-27). 시세 줄에 붙이는 것은 사용자 승인 뒤. 못 불러와도 다른 기능은 그대로
try:
    import toss
    app.include_router(toss.router)
except Exception as e:
    print(f"[toss] 모듈 로딩 실패: {e}")

# 한국 시장 지도 (kr_map.py, 2026-10-28): 코스피 200·코스닥 150 (운용사 ETF 구성 종목 — 못 받으면 시가총액 근사) — 토스 섹터·시가총액 + 네이버 실시간 + Yahoo 일봉. /api/mkt/kmap. 못 불러와도 다른 기능은 그대로
try:
    import kr_map
    app.include_router(kr_map.router)
except Exception as e:
    print(f"[kr_map] 모듈 로딩 실패: {e}")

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
    # 1~12월(12칸) + 공백(1칸) + 연1회성예금(1칸) 합산용 14칸 해시맵 초기화
    monthly_cashflow = {month: 0.0 for month in range(1, 15)}
    detailed_monthly = [] 
    
    usd_to_krw = get_usd_krw_rate()
    
    asset_summary = {
        "total_krw": 0.0, "foreign_usd": 0.0, "domestic_krw": 0.0,
        "foreign_breakdown": [], "domestic_breakdown": []
    }

    tax_tracking = {
        "financial_income_pre_tax": 0.0, 
        "health_qual_income": 0.0, 
        "health_prem_income": 0.0  
    }

    # 1. 고정/수동 자산 연산 (채권, 예금, 임대, 연금)
    for asset in portfolio.manual_assets:
        amts = [0.0] * 14
        tax_rate = 0.154
        tax_name = "이자소득세"
        is_financial = False
        is_pension = False
        
        if asset.asset_type == 'other':
            if '연금' in asset.name:
                tax_rate = 0.055; tax_name = "연금소득세"; is_pension = True
            else: tax_name = "기타소득세/임대소득"
        else: is_financial = True
                
        tax_str = f"적용됨 ({tax_rate*100:.1f}% {tax_name})" if asset.apply_tax else "미적용 (세전 수령)"

        if asset.asset_type in ['bond', 'deposit']:
            asset_summary["domestic_krw"] += asset.principal
            asset_summary["total_krw"] += asset.principal
            asset_summary["domestic_breakdown"].append({"name": asset.name, "value_krw": asset.principal})

        pre_tax_annual = 0.0
        
        # 예금 자산의 단리/월복리 세전 총액 계산
        if asset.asset_type == 'deposit':
            if asset.interest_type == 'compound':
                current_balance = asset.principal
                monthly_rate = asset.annual_rate / 12
                for m in range(12): current_balance += (current_balance * monthly_rate)
                pre_tax_annual = current_balance - asset.principal
            else:
                pre_tax_annual = asset.principal * asset.annual_rate
        else: 
            pre_tax_annual = asset.principal * asset.annual_rate
            
        if is_financial: tax_tracking["financial_income_pre_tax"] += pre_tax_annual
        
        if asset.apply_health:
            if is_pension:
                tax_tracking["health_qual_income"] += pre_tax_annual
                tax_tracking["health_prem_income"] += pre_tax_annual * 0.5
            else:
                tax_tracking["health_qual_income"] += pre_tax_annual
                tax_tracking["health_prem_income"] += pre_tax_annual

        post_tax_annual = pre_tax_annual * (1 - tax_rate) if asset.apply_tax else pre_tax_annual

        # 🚀 [핵심 수정] 정기예금 분리 적용 구조
        if asset.asset_type == 'deposit':
            amts[13] = post_tax_annual  # 예금은 단리/복리 상관없이 무조건 14번째 칸에 일시불 배정
            monthly_cashflow[14] += post_tax_annual
        else:
            if asset.payment_frequency == 12:
                for m in range(12): amts[m] = post_tax_annual / 12; monthly_cashflow[m+1] += post_tax_annual / 12
            elif asset.payment_frequency == 4:
                for m in [2, 5, 8, 11]: amts[m] = post_tax_annual / 4; monthly_cashflow[m+1] += post_tax_annual / 4
            elif asset.payment_frequency == 2:
                for m in [5, 11]: amts[m] = post_tax_annual / 2; monthly_cashflow[m+1] += post_tax_annual / 2
            elif asset.payment_frequency == 1:
                # 🚀 채권(및 기타자산)의 연 1회 수령은 기존 약속대로 12월(11번 인덱스)에 정상 귀속
                amts[11] = post_tax_annual; monthly_cashflow[12] += post_tax_annual
        
        display_name = f"{asset.name} (세후)" if asset.apply_tax else f"{asset.name} (세전)"
        detailed_monthly.append({"name": display_name, "data": amts, "tax_info": tax_str})

    # 2. 실시간 주식/ETF 자산 연산
    for stock in portfolio.stocks:
        amts = [0.0] * 14
        pre_tax_annual = 0.0
        
        if stock.market == 'US':
            price_usd, div_usd = get_stock_data_us(stock.ticker)
            
            value_usd = price_usd * stock.shares
            value_krw = value_usd * usd_to_krw
            asset_summary["foreign_usd"] += value_usd
            asset_summary["total_krw"] += value_krw
            asset_summary["foreign_breakdown"].append({"name": stock.ticker.upper(), "value_usd": value_usd, "value_krw": value_krw})

            pre_tax_annual = div_usd * stock.shares * usd_to_krw
            tax_tracking["financial_income_pre_tax"] += pre_tax_annual
            
            if stock.apply_health:
                tax_tracking["health_qual_income"] += pre_tax_annual
                tax_tracking["health_prem_income"] += pre_tax_annual

            post_tax_annual = pre_tax_annual * (1 - 0.150) if stock.apply_tax else pre_tax_annual
            tax_str = "적용됨 (15.0% 해외주식 배당소득세)" if stock.apply_tax else "미적용 (세전 수령)"
            for m in [2, 5, 8, 11]: amts[m] = post_tax_annual / 4; monthly_cashflow[m+1] += post_tax_annual / 4
                
        elif stock.market == 'KR':
            price_krw, div_krw = get_stock_data_kr(stock.ticker)
            
            value_krw = price_krw * stock.shares
            asset_summary["domestic_krw"] += value_krw
            asset_summary["total_krw"] += value_krw
            asset_summary["domestic_breakdown"].append({"name": stock.ticker.upper(), "value_krw": value_krw})

            pre_tax_annual = div_krw * stock.shares
            tax_tracking["financial_income_pre_tax"] += pre_tax_annual
            
            if stock.apply_health:
                tax_tracking["health_qual_income"] += pre_tax_annual
                tax_tracking["health_prem_income"] += pre_tax_annual

            post_tax_annual = pre_tax_annual * (1 - 0.154) if stock.apply_tax else pre_tax_annual
            tax_str = "적용됨 (15.4% 국내주식 배당소득세)" if stock.apply_tax else "미적용 (세전 수령)"
            for m in [3, 11]: amts[m] = post_tax_annual / 2; monthly_cashflow[m+1] += post_tax_annual / 2
            
        display_ticker = f"{stock.ticker.upper()} (세후)" if stock.apply_tax else f"{stock.ticker.upper()} (세전)"
        detailed_monthly.append({"name": display_ticker, "data": amts, "tax_info": tax_str})

    return {
        "monthly_cashflow": monthly_cashflow,
        "detailed_monthly": detailed_monthly, 
        "total_annual_cashflow": sum(monthly_cashflow.values()),
        "asset_summary": asset_summary,
        "tax_tracking": tax_tracking
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)