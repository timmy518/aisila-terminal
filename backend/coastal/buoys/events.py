"""심해 부표 관측 모드."""
from coastal.buoys.deviation import deviation

def dart_eval(rows):
    """→ (마지막 시각, 형태, 수심 m, 편차 cm, 이벤트 시작). 형태: 1 = 15분(평소), 2 = 1분, 3 = 15초(이벤트 모드)"""
    if not rows: return None
    ts, typ, h = rows[-1]
    ev = [r for r in rows if r[1] in (2, 3) and ts - r[0] <= 4 * 3600]
    dev = deviation(rows, ts, h)
    return ts, ("event" if ev else "normal"), h, dev, (min(r[0] for r in ev) if ev else None)
