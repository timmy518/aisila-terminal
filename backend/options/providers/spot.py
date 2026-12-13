"""옵션 기초자산 대체 시세."""
from urllib.parse import quote

from markets.http import SESSION
from options.catalog import OPT_ROOTS
from options.values import _f, _opt_err

def _opt_spot(sym, code):
    """기초자산 값이 출처에 없을 때(OCC 만일 때 등) — Yahoo 일봉 차트의 마지막 값. 지수는 ^SPX 처럼"""
    for name in dict.fromkeys((["^" + code] if code in OPT_ROOTS else []) + [sym]):
        try:
            res = SESSION.get("https://query1.finance.yahoo.com/v8/finance/chart/" + quote(name), params={"range": "5d", "interval": "1d"}, timeout=15)
            if res.status_code != 200: continue
            v = _f(res.json()["chart"]["result"][0]["meta"].get("regularMarketPrice"))
            if v: return v
        except Exception as e: print("[market] 옵션 기초자산 값 실패 " + name + ": " + _opt_err(e))
    return None
