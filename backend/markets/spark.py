"""Yahoo 일괄 시세 요청."""
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote

from markets.http import SESSION

def yahoo_spark(symbols, rng, interval):
    def fetch(chunk):
        url = f"https://query1.finance.yahoo.com/v8/finance/spark?symbols={quote(','.join(chunk), safe=',')}&range={rng}&interval={interval}"
        res = SESSION.get(url, timeout=8)
        res.raise_for_status()
        return res.json()

    chunks = [symbols[i:i + 20] for i in range(0, len(symbols), 20)]  # 한 번에 20종목까지만 받아준다
    out = {}
    with ThreadPoolExecutor(max_workers=min(len(chunks), 6)) as pool:
        for part in pool.map(fetch, chunks): out.update(part)
    return out
