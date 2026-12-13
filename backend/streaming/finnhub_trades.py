"""Finnhub 체결 메시지 변환."""
from streaming.finnhub_filter import FH_CODES, _fh_ok
from streaming.trades import FH, _emit


def accept_trades(m):
    data = m.get("data") or []
    FH["count"] += len(data)
    rows = []
    for d in data:
        sym, price = str(d.get("s") or "").replace(".", "-"), d.get("p")
        for code in d.get("c") or []: FH_CODES[str(code)] = FH_CODES.get(str(code), 0) + 1
        if price and _fh_ok(sym, price): rows.append((sym, price, d.get("t"), d.get("v") or 0, "f"))
        else: FH["dropped"] = FH.get("dropped", 0) + 1
    _emit(rows)
