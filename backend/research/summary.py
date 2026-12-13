"""종목별 재무·시세 요약."""
import requests

from markets.instruments import RE_KR_TICKER
from markets.names import NAMES
from markets.tickers import ticker_key
from research.cache import stock_cached
from research.korean import load_kr_basic
from research.values import _num, _raw
from research.yahoo import yahoo_summary

def load_stock_summary(sym):
    kr = RE_KR_TICKER.fullmatch(sym)
    basic = {}
    if kr:
        basic = stock_cached("국내 시세", sym[:6], load_kr_basic, 30)
    try:
        d = yahoo_summary(sym, "price,summaryDetail,defaultKeyStatistics,financialData,assetProfile,calendarEvents,earnings")
    except (requests.RequestException, RuntimeError, ValueError):
        if not kr: raise
        d = {}  # 재무 자료가 없어도 국내 현재가는 표시한다
    price, detail, stats, fin, prof = (d.get(k) or {} for k in ("price", "summaryDetail", "defaultKeyStatistics", "financialData", "assetProfile"))
    chart = (d.get("earnings") or {}).get("financialsChart") or {}
    quarters, years = ([{"q": str(q.get("date")), "revenue": _raw(q, "revenue"), "earnings": _raw(q, "earnings")} for q in chart.get(key) or []] for key in ("quarterly", "yearly"))
    dates = ((d.get("calendarEvents") or {}).get("earnings") or {}).get("earningsDate") or []
    state = price.get("marketState") or ""
    ext = "pre" if state.startswith("PRE") else "post" if state.startswith("POST") or state == "CLOSED" else ""
    if kr:
        price = dict(price)
        px, diff = _num(basic.get("closePrice")), _num(basic.get("compareToPreviousClosePrice"))
        if px is not None:
            price.update(regularMarketPrice=px, regularMarketChange=diff,
                         regularMarketPreviousClose=px - diff if diff is not None else None,
                         regularMarketChangePercent=None)
            percent = _num(basic.get("fluctuationsRatio"))
            if percent is not None: price["regularMarketChangePercent"] = percent / 100
            state = {"OPEN": "REGULAR", "CLOSE": "CLOSED"}.get(basic.get("marketStatus"), state)
        if _raw(price, "regularMarketPrice") is None:
            raise ValueError("국내 시세를 받지 못했습니다")
        price.update(exchangeName=basic.get("stockExchangeName"), currency="KRW")
    return {
        "sym": sym, "name": price.get("longName") or price.get("shortName") or sym, "ko": basic.get("stockName") if kr else (NAMES.get() or {}).get(ticker_key(sym), ""),
        "exchange": price.get("exchangeName"), "type": price.get("quoteType"), "currency": price.get("currency"), "state": state,
        "sector": prof.get("sector"), "industry": prof.get("industry"),
        "price": _raw(price, "regularMarketPrice"), "prev": _raw(price, "regularMarketPreviousClose"), "change": _raw(price, "regularMarketChange"),
        "pct": (_raw(price, "regularMarketChangePercent") or 0) * 100,
        "extPrice": _raw(price, ext + "MarketPrice") if ext else None, "extPct": (_raw(price, ext + "MarketChangePercent") or 0) * 100 if ext else None, "extKind": ext,
        "dayLow": _raw(price, "regularMarketDayLow"), "dayHigh": _raw(price, "regularMarketDayHigh"), "lo52": _raw(detail, "fiftyTwoWeekLow"), "hi52": _raw(detail, "fiftyTwoWeekHigh"),
        "volume": _raw(price, "regularMarketVolume"), "avgVolume": _raw(detail, "averageVolume"), "marketCap": _raw(price, "marketCap"),
        "pe": _raw(detail, "trailingPE"), "forwardPe": _raw(detail, "forwardPE"), "eps": _raw(stats, "trailingEps"), "epsGrowth": _raw(fin, "earningsGrowth"),
        "revenue": _raw(fin, "totalRevenue"), "revenueGrowth": _raw(fin, "revenueGrowth"), "dividendYield": _raw(detail, "dividendYield"), "dividendRate": _raw(detail, "dividendRate"),
        "beta": _raw(detail, "beta"), "floatShares": _raw(stats, "floatShares"),
        "short": {"pctFloat": _raw(stats, "shortPercentOfFloat"), "shares": _raw(stats, "sharesShort"), "prior": _raw(stats, "sharesShortPriorMonth"),
                  "days": _raw(stats, "shortRatio"), "date": _raw(stats, "dateShortInterest")},
        "quarters": quarters, "years": years, "earningsDate": _raw({"d": dates[0]}, "d") if dates else None,
    }
