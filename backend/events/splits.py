"""Massive 주식 분할 정리."""
from events.dates import _iso_day
from events.massive import _massive
from markets.tickers import ticker_key

def _massive_splits(first, last, watched):
    """기간 안 액면분할·병합 → 달력 줄 [{date, sym, name, ratio}] (나스닥 _splits 와 같은 꼴, ratio 는 '새 주식:옛 주식' 예 8:1). 주식 배당은 뺀다."""
    rows = {}
    for it in _massive("/stocks/v1/splits", {"execution_date.gte": first.isoformat(), "execution_date.lte": last.isoformat(), "limit": 5000}):
        key, day = ticker_key(it.get("ticker") or ""), _iso_day(it.get("execution_date"))
        if key not in watched or not day or it.get("adjustment_type") not in ("forward_split", "reverse_split"): continue
        try: ratio = f"{float(it['split_to']):g}:{float(it['split_from']):g}"
        except (KeyError, TypeError, ValueError): continue
        rows.setdefault((day, key), {"date": day, "sym": it["ticker"], "name": watched[key], "ratio": ratio})
    return sorted(rows.values(), key=lambda r: (r["date"], r["sym"]))
