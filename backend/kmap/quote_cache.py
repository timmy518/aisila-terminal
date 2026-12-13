"""국내 지도 시세 캐시."""
import threading
import time

QUOTES, HIST = {}, {}  # idx -> (받은 시각, {종목: …}) — 가격은 짧게, 일봉은 3시간
Q_LOCK = threading.Lock()


def _cached(store, key, ttl, loader):
    """store[key] = (시각, 값). 오래됐으면 loader() — 실패하면 옛 값을 그대로 쓴다."""
    with Q_LOCK:
        at, val = store.get(key, (0.0, None))
        if time.time() - at <= ttl and val is not None: return at, val
    try:
        val = loader()
        with Q_LOCK: store[key] = (time.time(), val)
        return time.time(), val
    except Exception as e:
        print("[kr_map] 받기 실패:", key, type(e).__name__, str(e)[:120], flush=True)
        return at, val


ASKED = {}  # (보관 이름, 지수) -> 가격·일봉을 받을 때 물은 종목들


def _fresh_if_changed(idx, codes):
    """지도 명단이 바뀌었으면(근사 → 실제 구성 종목, 지수 변경) 가격·일봉 보관 시각을 지워 다음 받기에서 새 명단으로 받게 한다
    — 보관 시간(장 밖 가격 30분·일봉 3시간)이 남아 새 종목 칸이 빠지거나 5D·20D 가 비지 않게. 옛 값은 받기에 실패할 때 쓰도록 남긴다"""
    want = frozenset(codes)
    with Q_LOCK:
        for name, store in (("q", QUOTES), ("h", HIST)):
            if ASKED.get((name, idx)) != want:
                ASKED[(name, idx)] = want
                if idx in store: store[idx] = (0.0, store[idx][1])
