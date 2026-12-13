"""한글 종목명 조회."""
from concurrent.futures import ThreadPoolExecutor

from markets.cache import Cache
from markets.http import SESSION
from markets.tickers import ticker_key

def load_names():
    """미국 상장 종목의 한국어 이름. 거래소별로 시가총액이 큰 순서대로 1,000개씩 받는다 (한 번에 100개까지만 준다)."""
    def fetch(job):
        exchange, page = job
        try:
            res = SESSION.get(f"https://api.stock.naver.com/stock/exchange/{exchange}/marketValue?page={page}&pageSize=100", timeout=15)
            res.raise_for_status()
            return res.json().get("stocks") or []
        except Exception as e:
            print(f"[market] 한국어 종목명 {exchange} {page}쪽 실패: {e}")
            return []

    jobs = [(exchange, page) for exchange in ("NASDAQ", "NYSE") for page in range(1, 11)] + [("AMEX", page) for page in range(1, 4)]
    names = {}
    with ThreadPoolExecutor(max_workers=4) as pool:
        for stocks in pool.map(fetch, jobs):
            for s in stocks:
                if s.get("symbolCode") and s.get("stockName"): names[ticker_key(s["symbolCode"])] = s["stockName"]
    if len(names) < 500: raise RuntimeError(f"한국어 종목명이 너무 적음: {len(names)}개")
    return names


def with_korean(rows):
    """sym이 있는 행들에 한국어 이름(ko)을 붙인다. 화면에서 한국어·영어를 골라 볼 수 있게 원래 이름은 그대로 둔다."""
    names = NAMES.get() or {}
    return [{**r, "ko": names.get(ticker_key(r["sym"]), "")} for r in rows]


NAMES = Cache("한글종목명", load_names, 86400)
