"""지역 경제지표 카드."""
from regional.formats import period

thin = lambda points, step: points[::-step][::-1]  # 촘촘한 자료를 성기게 (마지막 값은 남긴다)


def card(name, points, fmt, tip="", spark=True, prev=True):
    """지표 카드 하나. points: [(시점, 값)…] 오래된 것부터. fmt: 값을 글로 바꾸는 함수. prev=False면 '이전 값'을 적지 않는다 (날마다 나오는 자료)"""
    if not points: return None
    (when, value), prev = points[-1], points[-2][1] if prev and len(points) > 1 else None
    note = period(when) + (f" · 이전 {fmt(prev)}" if prev is not None else "")
    return {"name": name, "value": fmt(value), "note": note, "dir": 0 if prev is None else (value > prev) - (value < prev), "tip": tip,
            "spark": [round(v, 4) for _, v in points[-36:]] if spark and len(points) > 2 else None}
