"""계정 API 응답 형식."""
from fastapi.responses import JSONResponse

def say(ok, note="", code=200, **more): return JSONResponse({"ok": ok, "note": note, **more}, status_code=code)
