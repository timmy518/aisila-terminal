"""해외 종목 검색 결과 선별."""
from markets.instruments import RE_KR_TICKER
from markets.tickers import ticker_key
from research.search_types import RE_ANY_SYMBOL, SEARCH_TYPES, US_EXCHANGES
from research.symbols import RE_SYMBOL


def add_quotes(items, rows, seen, names, wide, research):
    for item in items:
        sym, kind = item.get("symbol") or "", item.get("quoteType")
        if sym in seen: continue
        if wide:
            if kind not in SEARCH_TYPES or not RE_ANY_SYMBOL.match(sym): continue
        else:
            if research and kind in ("EQUITY", "ETF") and RE_KR_TICKER.fullmatch(sym):
                rows.append({"sym": sym, "name": item.get("longname") or item.get("shortname") or "", "ko": "", "exch": sym[-2:], "type": kind})
                seen.add(sym)
                continue
            if kind not in ("EQUITY", "ETF", "INDEX") or not RE_SYMBOL.match(sym): continue
            if kind != "INDEX" and item.get("exchange") not in US_EXCHANGES: continue
        seen.add(sym)
        rows.append({"sym": sym, "name": item.get("longname") or item.get("shortname") or "", "ko": names.get(ticker_key(sym), "") if kind in ("EQUITY", "ETF") and RE_SYMBOL.match(sym) and "." not in sym else "", "exch": item.get("exchDisp") or "", "type": kind})
