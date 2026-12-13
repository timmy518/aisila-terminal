"""랩 증권 검색."""
import requests

from series_lab.request import BROWSER


def symbol_rows(q):
    rows = []
    try:
        res = requests.get("https://query2.finance.yahoo.com/v1/finance/search", params={"q": q, "quotesCount": 12, "newsCount": 0}, headers=BROWSER, timeout=10)
        for item in res.json().get("quotes") or []:
            if item.get("symbol"): rows.append({"key": f"yahoo:{item['symbol']}", "name": item.get("longname") or item.get("shortname") or item["symbol"],
                                                "note": " · ".join(x for x in (item.get("quoteType"), item.get("exchDisp")) if x)})
    except Exception: pass
    return rows
