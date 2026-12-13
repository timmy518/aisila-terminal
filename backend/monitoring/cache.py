"""관제 자료 캐시."""
import threading
import time

from its_quota import QuotaStop

MEM, LOCKS, GUARD, ERRORS, FAILED = {}, {}, threading.Lock(), {}, {}  # 캐시: 이름 -> (받은 시각, 값) · 방금 실패한 것: 이름 -> (시각, 사유)


def cached(key, ttl, make):
    """ttl초 안에는 받아 둔 값을 준다. 새로 받다가 실패하면 전에 받아 둔 값을 잠시 더 쓴다."""
    with GUARD: lock = LOCKS.setdefault(key, threading.Lock())
    with lock:
        hit, now = MEM.get(key), time.time()
        if hit and now - hit[0] < ttl: return hit[1]
        bad = FAILED.get(key)
        if bad and now - bad[0] < 30 and not hit:
            if bad[1] == "QuotaStop":
                raise QuotaStop(bad[2])
            raise RuntimeError(bad[1])
        try: value = make()
        except Exception as e:
            # 요청 예외에는 주소·인증값이 들어갈 수 있다. 내부 한도 안내만 보관한다.
            kind = type(e).__name__
            quota = str(e)[:140] if isinstance(e, QuotaStop) else ""
            ERRORS[key.split(":")[0]] = f"{time.strftime('%H:%M')} {quota or kind}"
            FAILED[key] = (now, kind, quota)
            if len(FAILED) > 300: FAILED.clear()
            if not hit: raise
            MEM[key] = (now - ttl + min(60, ttl), hit[1])
            return hit[1]
        MEM[key] = (now, value)
        ERRORS.pop(key.split(":")[0], None)
        if len(MEM) > 500:
            for old in sorted(MEM, key=lambda k: MEM[k][0])[:120]: del MEM[old]
        return value
