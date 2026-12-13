"""Nasdaq 배당·분할."""
from events.dates import _cal_us_date
from events.nasdaq import _nasdaq
from events.watchlist import _div_watched
from markets.tickers import ticker_key

def _div_day(day):
    watched, rows = _div_watched(), []
    for it in (_nasdaq(f"dividends?date={day.isoformat()}").get("calendar") or {}).get("rows") or []:
        key = ticker_key(it.get("symbol", ""))
        if key not in watched: continue
        try: pay = _cal_us_date(it.get("payment_Date") or "")
        except ValueError: pay = ""
        rows.append({"date": day.isoformat(), "sym": it["symbol"], "name": watched[key] or it.get("companyName", ""),
                     "rate": it.get("dividend_Rate"), "pay": pay})
    return rows


def _splits(today):
    watched, rows = _div_watched(), []
    for it in _nasdaq(f"splits?date={today.isoformat()}").get("rows") or []:
        key = ticker_key(it.get("symbol", ""))
        if key not in watched: continue
        try: rows.append({"date": _cal_us_date(it.get("executionDate") or ""), "sym": it["symbol"], "name": watched[key] or it.get("name", ""), "ratio": it.get("ratio", "")})
        except ValueError: continue
    return rows
