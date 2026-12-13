"""지역 시장 가격 패널."""
from regional.formats import cls, sign
from regional.volatility import realized_vol

def market_panel(px, pairs, vol_of=None, sub="Yahoo · 전일 종가 기준"):
    """지수·환율 줄: 현재 값, 전일 대비, 60일 흐름. vol_of: (종목, 이름)을 주면 그 지수의 실현 변동성 줄을 더한다"""
    rows = []
    for sym, name, digits in pairs:
        c = [x for _, x in px.get(sym, [])]
        if not c: continue
        if len(c) < 2:  # Yahoo가 지난 값 없이 마지막 값만 주는 종목 (일부 지수)
            rows.append({"name": name, "value": f"{c[-1]:,.{digits}f}", "chg": "", "cls": "flat", "note": sym + " · 지난 값이 없어 변화는 표시하지 못한다", "spark": None})
            continue
        d1 = (c[-1] / c[-2] - 1) * 100
        rows.append({"name": name, "value": f"{c[-1]:,.{digits}f}", "chg": sign(d1, 2, "%"), "cls": cls(d1), "note": sym, "spark": [round(x, 4) for x in c[-60:]]})
    if vol_of:
        s = px.get(vol_of[0], [])
        vols = [v for v in (realized_vol(s[:len(s) - back]) for back in range(59, -1, -1)) if v is not None]
        if vols: rows.append({"name": f"{vol_of[1]} 실현 변동성(20일)", "value": f"{vols[-1]:.1f}%", "chg": sign(vols[-1] - vols[-2], 1, "%p") if len(vols) > 1 else "", "cls": "flat",
                              "note": "최근 20거래일 일간 수익률의 표준편차를 연율로 바꾼 값. 이 시장은 무료로 받을 수 있는 변동성 지수가 없어 대신 보여 준다", "spark": [round(v, 2) for v in vols]})
    if not rows: raise RuntimeError("시세를 받지 못함")
    return {"kind": "rows", "sub": sub, "rows": rows}
