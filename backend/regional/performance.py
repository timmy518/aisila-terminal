"""지역 수익률·업종 순위."""
from datetime import datetime, timezone

def perf_panel(px, pairs):
    """수익률 표: 1일·1주·1달·연초 이후"""
    this_year, rows = datetime.now(timezone.utc).year, []
    for sym, name in pairs:
        s = px.get(sym, [])
        if len(s) < 25: continue
        c = [x for _, x in s]
        chg = lambda base: round((c[-1] / base - 1) * 100, 2)
        before = [x for t, x in s if datetime.fromtimestamp(t, timezone.utc).year < this_year]  # 작년 마지막 종가가 연초 이후의 기준
        rows.append({"name": name, "sym": sym, "vals": [chg(c[-2]), chg(c[-6]), chg(c[-22]), chg(before[-1]) if before else None]})
    if not rows: raise RuntimeError("시세를 받지 못함")
    return {"kind": "perf", "sub": "Yahoo", "cols": ["1일", "1주", "1달", "연초 이후"], "rows": rows}


def sector_panel(px, pairs, sub):
    """업종 ETF의 등락률: 1일·5일·20일. 막대는 1일"""
    rows = []
    for sym, name in pairs:
        c = [x for _, x in px.get(sym, [])]
        if len(c) < 22: continue
        rows.append({"name": name, "sym": sym, "vals": [round((c[-1] / c[-n] - 1) * 100, 2) for n in (2, 6, 21)]})
    if not rows: raise RuntimeError("시세를 받지 못함")
    return {"kind": "bars", "sub": sub, "unit": "%", "cols": ["1일", "5일", "20일"], "rows": sorted(rows, key=lambda r: -r["vals"][0])}
