"""국내 조위 자료 재조회 관리."""
import threading
import time

from coastal.korea.refresh import refresh
from coastal.korea.state import LOCK, STATE
from coastal.policy import EVERY_S

def state():
    """지금 상태 (5분 보관). 오래됐으면 뒤에서 새로 받기 시작하고, 받아 둔 것을 바로 돌려준다"""
    with LOCK:
        stale = time.time() - STATE["at"] > EVERY_S
        if stale and not STATE["busy"]:
            STATE["busy"] = True
            threading.Thread(target=refresh, daemon=True, name="kr_tide").start()
        return {"at": int(STATE["at"]), "rows": list(STATE["rows"].values()), "error": STATE["error"], "busy": STATE["busy"]}
