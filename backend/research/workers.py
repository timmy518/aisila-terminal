"""리서치 병렬 조회."""
from concurrent.futures import ThreadPoolExecutor

STOCK_POOL = ThreadPoolExecutor(max_workers=12)


def _safe(fn, fallback):
    try: return fn()
    except Exception as e:
        print(f"[market] 종목 자료 일부 실패: {type(e).__name__}: {str(e)[:120]}")
        return fallback
