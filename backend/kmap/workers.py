"""국내 지도 조회 스레드 관리."""
import sys
import threading

from kmap.clock import _kr_open
from kmap.poll_loop import _rest_loop
from kmap.state import LIVE, LIVE_LOCK, THREADS
from kmap.viewers import _viewing

def _rest_thread_locked():
    """(LIVE_LOCK 안에서 부른다) 현재가 조회 스레드가 없고 띄울 때면 새 스레드를 만들어 돌려준다 — 시작은 잠금 밖에서 _start_rest 로.
    market 이 없으면(PC 시험) 띄우지 않는다"""
    if not (THREADS and LIVE["thread"] is None and _kr_open() and _viewing() and "market" in sys.modules): return None
    th = LIVE["thread"] = threading.Thread(target=_rest_loop, daemon=True, name="kmap-rest")
    return th


def _start_rest(th):
    if th is None: return
    try: th.start()
    except RuntimeError as e:  # 스레드를 못 띄우면 다음 /kmap 때 다시
        with LIVE_LOCK: LIVE["thread"] = None
        LIVE["error"] = "스레드 시작 실패: " + str(e)[:80]
