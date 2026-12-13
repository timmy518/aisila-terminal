from ui.pages import router as page_routes
from cashflow.routes import router as cashflow_routes
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import HTMLResponse
from typing import Dict, Optional
import pandas as pd
import os
from version import __version__
from worker_lifecycle import WorkerGroup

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

app.include_router(page_routes)
app.include_router(cashflow_routes)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)