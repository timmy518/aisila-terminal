"""국내 지도 보조 시세 반복 조회."""
import time

import toss
from kmap.clock import _kr_open
from kmap.poll_quotes import _rest_once
from kmap.state import LIVE, LIVE_LOCK, REST_EVERY
from kmap.viewers import _receiving, _viewing

def _rest_loop():
    """한국 지도를 보는 동안 REST_EVERY 초마다 _rest_once → push. 지도 전용 줄을 받는 화면이 없으면 부르지 않고 기다린다.
    보는 지도가 VIEW_TTL 초 동안 없거나 장이 닫히면 멈춘다. 실패하면 6·12·24·48·60초 쉬었다가 다시 (토스 쪽 429·연결 실패는 toss.get 이 먼저 다룬다)"""
    while True:
        with LIVE_LOCK:
            if not (_viewing() and _kr_open()):
                LIVE.update(thread=None, state="쉬는 중", rest_syms=0)
                return
        t0, gap = time.time(), REST_EVERY
        try:
            if not (toss.conf("toss_client_id") and toss.conf("toss_client_secret")):
                LIVE["state"], gap = "쉬는 중 (토스 열쇠 없음)", 10.0
            elif not _receiving():
                LIVE.update(state="쉬는 중 (지도 실시간 줄을 받는 화면 없음)", rest_syms=0)
            else:
                rows = _rest_once()  # 묶음마다 지도 줄에 넣는다
                LIVE.update(state="받는 중" if LIVE["rest_syms"] else "쉬는 중 (모두 실시간 연결로 받음)", polls=LIVE["polls"] + 1, rows=LIVE["rows"] + len(rows), fails=0, ok_at=time.time())
        except Exception as e:
            LIVE["fails"] += 1
            LIVE.update(state="다시 해 보는 중", error=time.strftime("%H:%M:%S") + " " + type(e).__name__ + ": " + str(getattr(e, "message", "") or e)[:120])
            if LIVE["fails"] in (1, 5): print("[kr_map] 토스 현재가 실패:", LIVE["error"], flush=True)
            gap = min(60.0, REST_EVERY * 2 ** min(LIVE["fails"], 5))
        time.sleep(max(0.5, gap - (time.time() - t0)))
