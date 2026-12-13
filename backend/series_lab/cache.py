"""랩 시계열 요청 캐시."""
from weakref import WeakValueDictionary
import threading
import time

from fastapi import HTTPException

from series_lab.providers import SOURCES
from series_lab.request import RE_KEY

CACHE, LOCKS, GUARD = {}, WeakValueDictionary(), threading.Lock()  # key -> (받은 시각, 자료)


def load_series(key):
    m = RE_KEY.match(key or "")
    if not m or m.group(1) not in SOURCES: raise HTTPException(status_code=400, detail=f"자료 이름은 '소스:코드' 꼴이어야 합니다 (소스: {', '.join(SOURCES)})")
    loader, ttl = SOURCES[m.group(1)]
    # A reference held by each caller keeps a shared lock alive until its last waiter leaves.
    with GUARD:
        lock = LOCKS.setdefault(key, threading.Lock())
    with lock:  # 같은 자료를 동시에 두 번 받지 않는다
        with GUARD:
            hit = CACHE.get(key)
        if hit and time.time() - hit[0] < ttl: return hit[1]
        try: data = loader(m.group(2))
        except LookupError as e: raise HTTPException(status_code=404, detail=str(e))
        except Exception as e:
            if hit: return hit[1]  # 새로 받지 못하면 전에 받아 둔 것이라도
            raise HTTPException(status_code=502, detail=f"자료를 받지 못했습니다 ({type(e).__name__})")
        with GUARD:
            CACHE[key] = (time.time(), data)
            for old in sorted(CACHE, key=lambda k: CACHE[k][0])[:-120]:
                del CACHE[old]
        return data
