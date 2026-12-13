"""지역 지표 임시 저장."""
import time

MEMO = {}  # 이름 -> (받은 때, 값). 화면은 5분마다 다시 받지만, 하루에 한 번 바뀌는 자료나 요청 한도가 빡빡한 출처는 여기서 더 오래 붙잡아 둔다


def memo(key, ttl, fn):
    hit = MEMO.get(key)
    if hit and time.time() - hit[0] < ttl: return hit[1]
    try: value = fn()
    except Exception:
        if hit: return hit[1]  # 새로 받지 못하면 전에 받은 것을 쓴다
        raise
    MEMO[key] = (time.time(), value)
    return value
