from cashflow.simulator import simulate
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import HTMLResponse
from typing import Dict, Optional
import pandas as pd
import os
from version import __version__
from worker_lifecycle import WorkerGroup
from cashflow.models import PortfolioRequest
from cashflow.exchange import get_usd_krw_rate
from cashflow.us import get_stock_data_us
from cashflow.kr import get_stock_data_kr

workers = WorkerGroup()
app = FastAPI(title="Portfolio Cashflow Terminal API", version=__version__, lifespan=workers.lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,  # 로그인 쿠키를 다른 사이트의 요청에 실어 보내지 못하게 (2026-10-14 사이트 전체 로그인과 함께)
    allow_methods=["*"],
    allow_headers=["*"],
)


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