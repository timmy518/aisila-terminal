"""보조 시세의 시간대별 가격 선택."""
from relay.state import GOOGLE, LAST, LOCK, NEWS, STATE


def publish_rows(rows, regular, stamp):
    with LOCK:
        for sym, _, price, ext in rows:
            use_ext = not regular and ext
            if not (price > 0): continue
            STATE["seq"] += 1
            LAST[sym] = [STATE["seq"], round(ext if use_ext else price, 6), 2 if use_ext else 1, stamp]
        GOOGLE["rows"] += len(rows)
    with NEWS: NEWS.notify_all()
