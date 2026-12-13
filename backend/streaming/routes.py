"""체결 대기 API."""
import threading
import time

from fastapi import APIRouter

from markets.instruments import RE_KR_TICKER, RE_US_TICKER
from streaming.finnhub import _fh_key, _fh_run, _key_tag
from streaming.google import G_IDS
from streaming.naver import N_INDEX
from streaming.polling import POLL, POLLERS, _poll_run
from streaming.trades import FH, FH_COND

router = APIRouter()

@router.get("/trades")
def get_trades(after: int = 0, syms: str = "", tape: str = ""):
    """여러 출처에서 모은 새 값을 이어 받는다. after 뒤의 값이 생기면 곧바로 돌려주고, 없으면 20초까지 기다렸다가 빈 목록을 준다 (화면은 받자마자 다시 요청한다).
    syms: 화면이 차트로 보고 있는 종목들(쉼표). rows: [종목, 가격, 시각(ms), 수량, 출처] — 출처 f: Finnhub 건별 체결, g: 구글, n: 네이버"""
    key, now = _fh_key(), time.time()
    if tape == "kr": FH["kr_tape"] = now  # 시장 탭이 국내 체결 테이프를 보는 중 (10-28) — _watched 가 국내 40종목을 넣는다
    for sym in syms.upper().split(",")[:30]:
        sym = sym.strip()
        if RE_US_TICKER.match(sym) or RE_KR_TICKER.match(sym) or sym in G_IDS or sym in N_INDEX: FH["want"][sym] = now
    with FH_COND:
        FH["seen"] = now
        if len(FH["want"]) > 300:
            for sym in [s for s, at in FH["want"].items() if now - at > 300]: FH["want"].pop(sym, None)
        if not key: FH["state"] = "열쇠 없음"
        elif _key_tag(key) != FH["bad"] and not FH["thread"]:
            FH["thread"] = threading.Thread(target=_fh_run, args=(key,), daemon=True)
            FH["thread"].start()
        for name, args in POLLERS.items():
            if not POLL[name]["thread"]:
                POLL[name]["thread"] = threading.Thread(target=_poll_run, args=(name,) + args, daemon=True)
                POLL[name]["thread"].start()
        if after <= 0 or after > FH["seq"] or FH["seq"] - after > 2000: after = FH["seq"]  # 처음이거나, 서버가 다시 켜졌거나, 너무 밀렸으면 지금부터
        end = now + (20 if FH["waiting"] < 12 else 1)  # 기다리는 화면이 너무 많으면 오래 붙잡지 않는다 (요청을 처리할 일꾼이 모자라지 않게)
        FH["waiting"] += 1
        try:
            while FH["seq"] <= after and time.time() < end: FH_COND.wait(timeout=max(0.05, end - time.time()))
        finally: FH["waiting"] -= 1
        fresh = FH["seq"] > after
    if fresh: time.sleep(0.1)  # 잇달아 오는 값을 0.1초 모아 한 번에 보낸다
    with FH_COND:
        first = FH["trades"][0][0] if FH["trades"] else 0
        rows = FH["trades"][max(0, after + 1 - first):][:1500] if FH["trades"] else []
    return {"seq": rows[-1][0] if rows else after, "rows": [list(t[1:]) for t in rows], "state": FH["state"],
            "sources": {"finnhub": FH["state"], "google": POLL["google"]["state"], "naver": POLL["naver"]["state"]}}
