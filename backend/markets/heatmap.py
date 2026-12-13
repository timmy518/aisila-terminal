"""미국 시장 지도 자료."""
from markets.cache import Cache
from markets.constituents import CONSTITUENTS
from markets.refresh import map_ttl
from markets.series import _closes
from markets.spark import yahoo_spark

def load_map():
    stocks = CONSTITUENTS.get()
    if not stocks: raise RuntimeError("구성 종목 없음")
    raw = yahoo_spark([s["sym"] for s in stocks], "3mo", "1d")
    rows = []
    for s in stocks:
        c = _closes(raw.get(s["sym"], {}))
        if len(c) < 2: continue
        chg = lambda n: round((c[-1] / c[-1 - n] - 1) * 100, 2) if len(c) > n else None
        rows.append({**s, "price": c[-1], "d1": chg(1), "d5": chg(5), "d20": chg(20)})
    if len(rows) < 300: raise RuntimeError(f"종목 시세 부족: {len(rows)}개")
    return rows


MAP = Cache("시장지도", load_map, map_ttl)
