"""Serve the terminal shell and the standalone cashflow page."""
from fastapi import APIRouter
from fastapi.responses import HTMLResponse

from ui.assets import page

router = APIRouter()


# 메인은 터미널 셸(terminal.html). 파일이 없으면 기존 현금흐름 화면을 그대로 보여준다
@router.get("/", response_class=HTMLResponse)
async def get_terminal_page():
    return page("terminal.html") or page("index.html") or "<h1>index.html Not Found</h1>"

@router.get("/cashflow", response_class=HTMLResponse)
async def get_index_page():
    return page("index.html") or "<h1>index.html Not Found</h1>"
