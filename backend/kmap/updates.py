"""국내 지도 체결 API."""
import time

from fastapi import APIRouter

from kmap.state import LIVE, LIVE_LOCK, TICKS, TICK_COND, TICK_GATHER, TICK_MAX
from kmap.values import INDEXES
from kmap.workers import _rest_thread_locked, _start_rest

router = APIRouter()

@router.get("/kmap/ticks")
def get_kmap_ticks(after: int = 0, idx: str = "", leave: str = ""):
    """한국 지도 전용 실시간 줄 (11-06): after 번호 뒤에 들어온 지도 값을 준다(idx 를 주면 그 지도 종목만). 새 값이 없으면 20초까지 기다린다(화면은 받자마자 다시 부른다).
    /trades 와 따로라 market 수집(네이버 2초·구글·Finnhub)을 깨우지 않고, 지도 값이 /trades 를 받는 다른 화면에 가지 않는다.
    부르는 동안이 '받는 화면이 있음'(토스 실시간 연결·현재가 조회를 쓰는 조건)이다. leave: 방금 떠난 지도 — 30초 기다리지 않고 바로 뺀다(실시간 연결 자리·현재가 조회를 비움).
    rows: [Yahoo 꼴, 가격, 체결 시각 ms, 출처]"""
    now = time.time()
    with LIVE_LOCK:
        LIVE["tick_seen"] = now
        if leave in INDEXES and leave != idx: LIVE["views"].pop(leave, None)  # 다른 기기가 그 지도를 보고 있으면 그쪽이 10초 안에 다시 넣는다
        if idx in INDEXES and idx in LIVE["syms"]: LIVE["views"][idx] = now  # 보는 중 (10초마다 오는 /kmap 이 늦어도 끊기지 않게)
        th = _rest_thread_locked()
    _start_rest(th)
    with TICK_COND:
        if after <= 0 or after > TICKS["seq"] or TICKS["seq"] - after > TICK_MAX // 2: after = TICKS["seq"]  # 처음이거나, 서버가 다시 켜졌거나, 너무 밀렸으면 지금부터
        end = now + (20 if TICKS["waiting"] < 8 else 1)  # 기다리는 화면이 너무 많으면 오래 붙잡지 않는다 (일꾼이 모자라지 않게 — /trades 와 같은 방식)
        TICKS["waiting"] += 1
        try:
            while TICKS["seq"] <= after and time.time() < end: TICK_COND.wait(timeout=max(0.05, end - time.time()))
        finally: TICKS["waiting"] -= 1
        fresh = TICKS["seq"] > after
    if fresh: time.sleep(TICK_GATHER)  # 잇달아 오는 값을 조금 모아 한 번에 (칸 그리기는 50ms 묶음이라 0.25초면 충분)
    with TICK_COND:
        first = TICKS["rows"][0][0] if TICKS["rows"] else 0
        rows = TICKS["rows"][max(0, after + 1 - first):][:3000] if TICKS["rows"] else []
    seq = rows[-1][0] if rows else after  # 거르기 전 마지막 번호 — 거른 줄도 받은 것으로 친다
    if idx in INDEXES: rows = [r for r in rows if r[1].endswith(INDEXES[idx][3])]  # 고른 지도(.KS 코스피 · .KQ 코스닥) 종목만 (두 기기가 다른 지도를 볼 때)
    return {"seq": seq, "rows": [list(r[1:]) for r in rows]}
