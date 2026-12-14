"""Keep synchronous UI assembly off the request event loop."""
from fastapi import APIRouter
from fastapi.responses import HTMLResponse
from starlette.concurrency import run_in_threadpool

from ui.assets import page

router = APIRouter()


def _render(*names):
    for name in names:
        html = page(name)
        if html:
            return html
    return "<h1>index.html Not Found</h1>"


@router.get("/", response_class=HTMLResponse)
async def get_terminal_page():
    return await run_in_threadpool(_render, "terminal.html", "index.html")


@router.get("/cashflow", response_class=HTMLResponse)
async def get_index_page():
    return await run_in_threadpool(_render, "index.html")
