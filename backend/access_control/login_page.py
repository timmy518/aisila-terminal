"""로그인 화면 응답."""
from fastapi.responses import HTMLResponse

from access_control.page import PAGE


async def login_page(): return HTMLResponse(PAGE, headers={"Cache-Control": "no-store"})
