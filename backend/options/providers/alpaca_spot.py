"""알파카 기초자산 시세."""
from urllib.parse import quote

from options.providers.alpaca_client import ALPACA_DATA
from options.values import _f, _opt_err


def fetch_spot(code, head, fetch):
    spot = None
    try:
        s = fetch(ALPACA_DATA + "/v2/stocks/" + quote(code) + "/snapshot", {"feed": "iex"}, head)
        spot = _f((s.get("latestTrade") or {}).get("p")) or _f((s.get("dailyBar") or {}).get("c"))
    except Exception as e: print("[market] Alpaca 기초자산 값 실패: " + _opt_err(e))
    return spot
