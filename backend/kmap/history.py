"""국내 지도 Yahoo 일봉."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from urllib.parse import quote

from kmap.clock import KST
from kmap.transport import HTTP

def yahoo_daily(symbols):
    """{Yahoo 종목: [(날짜 'YYYY-MM-DD' 서울, 종가), …]} — 3개월 일봉, 한 번에 20종목 (market.yahoo_spark 와 같은 주소)"""
    def fetch(chunk):
        res = HTTP.get("https://query1.finance.yahoo.com/v8/finance/spark?symbols=" + quote(",".join(chunk), safe=",") + "&range=3mo&interval=1d", timeout=10)
        res.raise_for_status()
        return res.json()
    out = {}
    chunks = [symbols[i:i + 20] for i in range(0, len(symbols), 20)]
    with ThreadPoolExecutor(max_workers=min(len(chunks), 4) or 1) as pool:
        for part in pool.map(fetch, chunks):
            for sym, v in (part or {}).items():
                v = v or {}
                out[sym] = [(datetime.fromtimestamp(t, KST).strftime("%Y-%m-%d"), c) for t, c in zip(v.get("timestamp") or [], v.get("close") or []) if c is not None and t]
    return out
