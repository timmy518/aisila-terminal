from ui.pages import router as page_routes
from cashflow.routes import router as cashflow_routes
from fastapi import FastAPI
from terminal_app.http import configure_http
from version import __version__
from worker_lifecycle import WorkerGroup

workers = WorkerGroup()
app = FastAPI(title="Portfolio Cashflow Terminal API", version=__version__, lifespan=workers.lifespan)

configure_http(app)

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