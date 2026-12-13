"""미국 내부자 거래 내역."""
from research.nasdaq import nasdaq_api, nasdaq_symbol
from research.values import _num, _us_date

def load_stock_insider(sym):
    d = nasdaq_api(f"company/{nasdaq_symbol(sym)}/insider-trades?limit=40&type=ALL&sortColumn=lastDate&sortOrder=DESC") or {}
    rows = []
    for r in ((d.get("transactionTable") or {}).get("table") or {}).get("rows") or []:
        kind, shares, price = r.get("transactionType") or "", _num(r.get("sharesTraded")), _num(r.get("lastPrice"))
        side = "buy" if "Buy" in kind else "sell" if "Sell" in kind else "acquire" if "Acquisition" in kind else "dispose" if "Disposition" in kind else "other"
        rows.append({"name": (r.get("insider") or "").title(), "role": r.get("relation"), "date": _us_date(r.get("lastDate")), "kind": kind, "side": side,
                     "shares": shares, "price": price, "value": shares * price if shares and price else None, "held": _num(r.get("sharesHeld"))})
    counts = {}
    for r in (d.get("numberOfTrades") or {}).get("rows") or []:
        label = r.get("insiderTrade") or ""
        key = "buys" if "Buys" in label else "sells" if "Sells" in label else None
        if key: counts[key] = {"m3": _num(r.get("months3")), "m12": _num(r.get("months12"))}
    return {"rows": rows, "counts": counts}
