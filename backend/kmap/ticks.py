"""국내 지도 전용 체결 목록."""
from kmap.clock import _ms_day, _today
from kmap.state import TICKS, TICK_COND, TICK_MAX, TOSS_LAST

def push(rows):
    """지도 칸 값을 지도 전용 줄에 넣는다 — toss._send_kr(실시간 체결)·_rest_loop(현재가)가 부른다. rows: (Yahoo 꼴, 가격, 체결 시각 ms, 수량, 출처).
    오늘 체결 값은 TOSS_LAST 에도 남긴다(/kmap 이 그 가격으로 셈한다)"""
    if not rows: return
    today = _today()
    with TICK_COND:
        for r in rows:
            sym, price, ms = r[0], r[1], r[2]
            TICKS["seq"] += 1
            TICKS["rows"].append((TICKS["seq"], sym, price, ms, r[4] if len(r) > 4 else "t"))
            old = TOSS_LAST.get(sym[:6])
            if ms and _ms_day(ms) == today and (not old or ms >= old[1]): TOSS_LAST[sym[:6]] = (price, ms)  # 늦게 끝난 현재가 조회(옛 시각)가 새 체결을 덮지 않게
        if len(TICKS["rows"]) > TICK_MAX: del TICKS["rows"][:TICK_MAX // 2]
        if len(TOSS_LAST) > 3000: TOSS_LAST.clear()
        TICK_COND.notify_all()
