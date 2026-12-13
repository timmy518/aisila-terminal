"""장중 시세와 환율 결합."""
from regional.google import g_quotes
from regional.intraday.symbols import G_LIVE
from regional.memo import memo

def live_now(region):
    """그 지역 화면이 쓰는 종목의 장중 값을 한 번에: {이름표: {price, pct, at}}. 구글은 한 번의 요청으로, 환율은 서버의 Yahoo 시세에서 (4초 붙잡음)"""
    spec = G_LIVE[region]
    ids = [r[0] for r in spec["rows"]] + list(spec["perf"].values()) + list(spec["sectors"].values())
    def load():
        out = g_quotes(list(dict.fromkeys(i for i in ids if isinstance(i, tuple))))
        try:
            from markets.quotes import QUOTES
            quotes, at = QUOTES.get() or {}, QUOTES.ts
            for sym in {i for i in ids if isinstance(i, str)}:
                q = quotes.get(sym)
                if q and q.get("price") and q.get("prev"): out[sym] = {"price": q["price"], "pct": (q["price"] / q["prev"] - 1) * 100, "at": at, "name": sym}
        except Exception as e: print(f"[regions] {region} 환율 실패: {type(e).__name__}: {str(e)[:80]}")
        return out
    return memo("live_now_" + region, 4, load)
