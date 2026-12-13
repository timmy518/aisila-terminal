"""디지털 자산 분야별 비교."""
from regional.crypto.symbols import GECKO, SECTORS
from regional.formats import usd
from regional.http import get
from regional.memo import memo

def crypto_sectors(ctx):
    by = memo("gecko_cats", 900, lambda: {c["id"]: c for c in get(GECKO + "coins/categories", timeout=20).json()})
    rows = [{"name": name, "vals": [round(by[c]["market_cap_change_24h"], 2)], "tip": f"시가총액 {usd(by[c].get('market_cap') or 0)}"} for c, name in SECTORS if c in by and by[c].get("market_cap_change_24h") is not None]
    if not rows: raise RuntimeError("부문 자료를 받지 못함")
    return {"kind": "bars", "sub": "코인게코 · 부문 시가총액의 24시간 변화", "unit": "%", "cols": ["24시간"], "rows": sorted(rows, key=lambda r: -r["vals"][0])}
