"""체결 대기 API."""
from streaming.long_poll import wait_for_trades
from streaming.subscriptions import start_sources
from streaming.interest import watch_symbols
import time

from fastapi import APIRouter

from streaming.finnhub import _fh_key
from streaming.polling import POLL
from streaming.trades import FH, FH_COND

router = APIRouter()

@router.get("/trades")
def get_trades(after: int = 0, syms: str = "", tape: str = ""):
    """여러 출처에서 모은 새 값을 이어 받는다. after 뒤의 값이 생기면 곧바로 돌려주고, 없으면 20초까지 기다렸다가 빈 목록을 준다 (화면은 받자마자 다시 요청한다).
    syms: 화면이 차트로 보고 있는 종목들(쉼표). rows: [종목, 가격, 시각(ms), 수량, 출처] — 출처 f: Finnhub 건별 체결, g: 구글, n: 네이버"""
    key, now = _fh_key(), time.time()
    watch_symbols(syms, tape, now)
    with FH_COND:
        FH["seen"] = now
        if len(FH["want"]) > 300:
            for sym in [s for s, at in FH["want"].items() if now - at > 300]: FH["want"].pop(sym, None)
        start_sources(key)
        after, fresh = wait_for_trades(after, now)
    if fresh: time.sleep(0.1)  # 잇달아 오는 값을 0.1초 모아 한 번에 보낸다
    with FH_COND:
        first = FH["trades"][0][0] if FH["trades"] else 0
        rows = FH["trades"][max(0, after + 1 - first):][:1500] if FH["trades"] else []
    return {"seq": rows[-1][0] if rows else after, "rows": [list(t[1:]) for t in rows], "state": FH["state"],
            "sources": {"finnhub": FH["state"], "google": POLL["google"]["state"], "naver": POLL["naver"]["state"]}}
