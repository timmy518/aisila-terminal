"""교통정보 중복 요청과 캐시."""
import threading
import time

from traffic_kr.feed_state import ERRORS, GUARD, LOCKS, MEM
from traffic_kr.provider import fetch

def get(api, use, params, keep):
    """국가교통정보센터 한 번 (같은 물음은 keep초 붙잡는다) → 항목 목록. 못 받으면 FeedError 또는 its_quota.QuotaStop"""
    mark = (api, tuple(sorted((k, str(v)) for k, v in params.items())))
    hit = MEM.get(mark)
    if hit and time.time() - hit[0] < keep: return hit[1]
    with GUARD: lock = LOCKS.setdefault(mark, threading.Lock())  # 같은 물음끼리만 줄을 세운다 — 다른 구간의 예측은 동시에 받는다 (2026-10-18 길 찾기 빠르게)
    with lock:
        hit = MEM.get(mark)
        if hit and time.time() - hit[0] < keep: return hit[1]
        items = fetch(api, use, params)
        now = time.time()
        for old in [k for k, v in MEM.items() if now - v[0] > 7200]: del MEM[old]
        with GUARD:
            for old in [k for k, l in LOCKS.items() if k not in MEM and k != mark and not l.locked()]: del LOCKS[old]
        MEM[mark] = (now, items)
        ERRORS.pop(api, None)
        return items
