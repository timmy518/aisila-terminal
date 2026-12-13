"""해외 종목 자동 완성 요청."""
from markets.http import SESSION
from research.search_quotes import add_quotes


def add_global_listings(q, rows, seen, names, wide, research):
    res = SESSION.get("https://query1.finance.yahoo.com/v1/finance/search", params={"q": q, "quotesCount": 16 if wide else 10, "newsCount": 0}, timeout=10)
    res.raise_for_status()
    add_quotes(res.json().get("quotes") or [], rows, seen, names, wide, research)
