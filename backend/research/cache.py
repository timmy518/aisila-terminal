"""종목별 리서치 캐시."""
from fastapi import HTTPException

from markets.cache import Cache

STOCK_CACHE = {}  # (종류, 종목) -> Cache


def stock_cached(kind, sym, loader, ttl):
    key = (kind, sym)
    cache = STOCK_CACHE.get(key)
    if cache is None:
        if len(STOCK_CACHE) >= 600:  # 오래 안 본 종목부터 버린다
            for old in sorted(STOCK_CACHE, key=lambda k: STOCK_CACHE[k].ts)[:200]: STOCK_CACHE.pop(old, None)
        cache = STOCK_CACHE[key] = Cache(f"{kind}:{sym}", lambda: loader(sym), ttl)
    data = cache.get()
    if data is None: raise HTTPException(status_code=502, detail=f"{sym} {kind} 자료를 받지 못했습니다")
    return data
