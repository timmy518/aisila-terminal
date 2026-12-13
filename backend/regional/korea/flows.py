"""국내 시장 수급."""
from regional.formats import cls, period, sign
from regional.korea.naver import naver

def kr_flow(ctx):
    """오른·내린 종목 수와 투자자별 순매수 (네이버)"""
    rows, day = [], ""
    for code, name in (("KOSPI", "코스피"), ("KOSDAQ", "코스닥")):
        d = naver(f"index/{code}/integration")
        ud, deal = d.get("upDownStockInfo") or {}, d.get("dealTrendInfo") or {}
        count = lambda field: int(str(ud.get(field) or 0).replace(",", ""))
        up, down = count("riseCount"), count("fallCount")
        rows.append({"name": f"{name} 오른 · 내린 종목", "value": f"{up:,} · {down:,}", "chg": f"보합 {ud.get('steadyCount', '–')}", "cls": cls(up - down),
                     "note": f"상한가 {ud.get('upperCount', '–')} · 하한가 {ud.get('lowerCount', '–')}", "spark": None})
        day = str(deal.get("bizdate") or day)
        for field, who in (("foreignValue", "외국인"), ("institutionalValue", "기관"), ("personalValue", "개인")):
            try: v = float(str(deal.get(field)).replace(",", "").replace("+", ""))
            except ValueError: continue
            rows.append({"name": f"{name} {who} 순매수", "value": sign(v, 0, "억 원"), "chg": "", "cls": cls(v), "note": f"{period(day)} 기준 (장중에는 잠정치)", "spark": None})
        prog = d.get("programTrendInfo") or {}
        try:
            amount = lambda field: float(str(prog.get(field)).replace(",", "").replace("+", ""))
            rows.append({"name": f"{name} 프로그램 순매수", "value": sign(amount("indexTotalReal"), 0, "억 원"), "chg": "", "cls": cls(amount("indexTotalReal")),
                         "note": f"차익 {sign(amount('indexDifferenceReal'), 0)}억 원 · 비차익 {sign(amount('indexBiDifferenceReal'), 0)}억 원", "spark": None})
        except (TypeError, ValueError): pass
    if not rows: raise RuntimeError("네이버에서 받지 못함")
    return {"kind": "rows", "sub": f"네이버 · {period(day)}", "rows": rows}
