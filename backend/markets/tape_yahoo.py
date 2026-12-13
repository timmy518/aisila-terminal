"""미국 체결 테이프의 Yahoo 조회."""
from markets.series import _closes
from markets.spark import yahoo_spark
from markets.tape_symbols import TAPE_STOCKS

def _tape_yahoo():
    rows = []
    for sym, v in yahoo_spark(list(TAPE_STOCKS), "1d", "5m").items():
        closes = _closes(v)
        price = v.get("fulldayPrice") or (closes[-1] if closes else None)
        if price: rows.append({"sym": sym, "price": price, "ext": None, "prev": v.get("previousClose") or v.get("chartPreviousClose")})
    if not rows: raise RuntimeError("Yahoo 응답 종목 없음")
    return rows
