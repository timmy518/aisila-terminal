"""Nasdaq 종목 데이터 조회."""
from markets.http import SESSION

NASDAQ_API = "https://api.nasdaq.com/api"


def nasdaq_api(path):
    res = SESSION.get(f"{NASDAQ_API}/{path}", headers={"Accept": "application/json, text/plain, */*"}, timeout=15)
    res.raise_for_status()
    return res.json().get("data")


nasdaq_symbol = lambda sym: sym.replace("-", ".")
