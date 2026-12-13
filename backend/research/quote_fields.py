"""종목 가격과 거래량 항목."""
from research.values import _raw


def quote_fields(price, detail, ext):
    return {
        "price": _raw(price, "regularMarketPrice"), "prev": _raw(price, "regularMarketPreviousClose"), "change": _raw(price, "regularMarketChange"),
        "pct": (_raw(price, "regularMarketChangePercent") or 0) * 100,
        "extPrice": _raw(price, ext + "MarketPrice") if ext else None, "extPct": (_raw(price, ext + "MarketChangePercent") or 0) * 100 if ext else None, "extKind": ext,
        "dayLow": _raw(price, "regularMarketDayLow"), "dayHigh": _raw(price, "regularMarketDayHigh"), "lo52": _raw(detail, "fiftyTwoWeekLow"), "hi52": _raw(detail, "fiftyTwoWeekHigh"),
        "volume": _raw(price, "regularMarketVolume"), "avgVolume": _raw(detail, "averageVolume"), "marketCap": _raw(price, "marketCap"),
    }
