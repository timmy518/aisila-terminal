"""중계 시세 보조 자료 반영."""
import time

from relay.state import EXTRA, LAST, LOCK, NEWS, STATE

def inject(rows, src):
    """다른 출처의 값을 Yahoo 값과 같은 자리에 넣는다. rows: [(종목, 가격, 장 구분, 시각 ms)] — 지금 받는 화면들을 깨운다"""
    with LOCK:
        for sym, price, hours, ms in rows:
            STATE["seq"] += 1
            LAST[sym] = [STATE["seq"], round(price, 6), hours, ms]
        at, n = EXTRA.get(src, [0.0, 0])
        EXTRA[src] = [time.time(), n + len(rows)]
    with NEWS: NEWS.notify_all()


def toss_covering():
    """토스가 Yahoo 대신 받고 있나 (15초 안에 'toss-fb' 값을 넣었음)"""
    return time.time() - EXTRA.get("toss-fb", [0.0, 0])[0] < 15
