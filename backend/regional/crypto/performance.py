"""디지털 자산 기간별 등락."""
from regional.crypto.symbols import COINS, GECKO
from regional.http import get
from regional.memo import memo

def crypto_perf(ctx):
    rows = memo("gecko_markets", 300, lambda: get(GECKO + "coins/markets?vs_currency=usd&ids=" + ",".join(c for c, _ in COINS) + "&per_page=50&page=1&sparkline=false&price_change_percentage=24h,7d,30d,1y", timeout=15).json())
    by = {r["id"]: r for r in rows}
    out = [{"name": name, "sym": (by[c].get("symbol") or "").upper(), "vals": [None if by[c].get(f"price_change_percentage_{k}_in_currency") is None else round(by[c][f"price_change_percentage_{k}_in_currency"], 2) for k in ("24h", "7d", "30d", "1y")]}
           for c, name in COINS if c in by]
    if not out: raise RuntimeError("코인 시세를 받지 못함")
    return {"kind": "perf", "sub": "코인게코 · 달러 기준", "cols": ["1일", "7일", "30일", "1년"], "rows": out}
