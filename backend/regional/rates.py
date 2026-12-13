"""지역 금리와 만기별 차이."""
from regional.formats import sign

def rate_row(name, series, note="변화는 한 달 전(22거래일 전) 대비"):
    """금리 줄: 현재 값, 한 달 전 대비 변화(%p), 흐름. series: [(날짜, 값)…]"""
    v = [x for _, x in series]
    if not v: return None
    back = v[-23] if len(v) > 22 else v[0]
    return {"name": name, "value": f"{v[-1]:.2f}%", "chg": sign(v[-1] - back, 2, "%p"), "cls": "flat", "note": note, "spark": [round(x, 3) for x in v[-120:]]}


def spread_row(name, a, b, note):
    """금리차 줄: 같은 날짜끼리 뺀 값의 흐름"""
    other = dict(b)
    diff = [(d, v - other[d]) for d, v in a if d in other]
    if not diff: return None
    v = [x for _, x in diff]
    back = v[-23] if len(v) > 22 else v[0]
    return {"name": name, "value": sign(v[-1], 2, "%p"), "chg": sign(v[-1] - back, 2, "%p"), "cls": "flat", "note": note + " · 변화는 한 달 전 대비", "spark": [round(x, 3) for x in v[-120:]]}


def curve_panel(points, asof, sub):
    """금리 곡선: points는 [(만기 이름, 그 만기의 일별 값들)…]. 현재와 한 달 전(22거래일 전)"""
    out = [{"name": name, "now": s[-1][1], "month": (s[-23] if len(s) > 22 else s[0])[1]} for name, s in points if s]
    if len(out) < 3: raise RuntimeError("금리 자료 부족")
    return {"kind": "curve", "sub": sub, "asof": asof, "points": out}
