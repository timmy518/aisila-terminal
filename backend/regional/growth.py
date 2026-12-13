"""전년 같은 기간 대비 변화."""

def yoy(points):
    """월별 지수·금액 → 전년 같은 달 대비 증감률(%)"""
    by = dict(points)
    out = []
    for when, v in points:
        base = by.get(str(int(when[:4]) - 1) + when[4:])
        if base: out.append((when, (v / base - 1) * 100))
    return out
