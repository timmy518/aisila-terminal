"""옵션 체인 갱신 간격."""
from research.cache import STOCK_CACHE

def _opt_ttl(sym):
    """옵션 체인 기억 시간: 받은 자료가 알려 준 '다음 자료가 나오는 때'까지 (MarketData 무료 = 다음 거래일 9:30:01 ET · Alpaca 장중 = 15분)"""
    c = STOCK_CACHE.get(("옵션", sym))
    nxt = (c.data or {}).get("next") if c else None
    return max(60, nxt - c.ts) if nxt and c.ts else 60
