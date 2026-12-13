"""계정 관리 화면 응답."""
from fastapi.responses import HTMLResponse

from access_control.page import PAGE


async def account_page(): return HTMLResponse(PAGE, headers={"Cache-Control": "no-store"})
