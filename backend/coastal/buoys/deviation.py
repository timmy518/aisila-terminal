"""심해 부표 수심 편차 계산."""
from coastal.quadratic import quad_pred


def deviation(rows, ts, h):
    base = [r for r in rows if ts - 3 * 3600 <= r[0] < ts - 60]
    dev = None
    if len(base) >= 6:  # 앞 3시간을 2차식으로 맞춰 지금 값과 비교 (조석 어림 빼기)
        t0 = base[0][0]
        hours = [(r[0] - t0) / 3600 for r in base]
        heights = [r[2] for r in base]
        try:
            expected, = quad_pred(hours, heights, [(ts - t0) / 3600])
            dev = round((h - expected) * 100, 1)
        except ZeroDivisionError: dev = None
    return dev
