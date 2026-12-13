"""국제 조위 자료 재조회 관리."""
import threading
import time

from coastal.ioc.provider import key
from coastal.ioc.refresh import refresh
from coastal.ioc.rules import EVERY_S
from coastal.ioc.state import LOCK, STATE

def state():
    """지금 상태 (5분 보관). 오래됐으면 뒤에서 새로 받기 시작하고, 받아 둔 것을 바로 돌려준다"""
    with LOCK:
        if not key(): return {"at": 0, "rows": [], "error": "", "busy": False, "need": True}
        if time.time() - STATE["at"] > EVERY_S and not STATE["busy"]:
            STATE["busy"] = True
            threading.Thread(target=refresh, daemon=True, name="ioc_tide").start()
        return {"at": int(STATE["at"]), "rows": list(STATE["rows"].values()), "error": STATE["error"], "busy": STATE["busy"]}
