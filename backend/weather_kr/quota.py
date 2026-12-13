"""기상청 호출 예약과 사용량 반영."""
import time

from weather_kr.counters import RECENT, RECENT_LAB, USE, USE_LOCK
from weather_kr.errors import KmaError
from weather_kr.ledger import _roll, _save
from weather_kr.quota_policy import LAB, PER_MINUTE, STOP

def book(tag, lab=False):
    """부르기 전에: 한도를 넘지 않는지 보고 한 건을 센다. 넘으면 부르지 않고 KmaError"""
    with USE_LOCK:
        _roll()
        now = time.time()
        for q in (RECENT, RECENT_LAB):
            while q and now - q[0] > 60: q.popleft()
        why = ""
        if USE["calls"] >= STOP["calls"] or USE["bytes"] >= STOP["bytes"]: why = f"오늘 기상청 호출을 멈췄습니다 (하루 한도 보호: {USE['calls']:,}건 · {USE['bytes'] / 1024 ** 2:,.0f}MB). 한국 시각 자정에 다시 열립니다"
        elif len(RECENT) >= PER_MINUTE: why = "기상청 호출이 1분에 너무 많습니다. 잠시 뒤 다시"
        elif lab and (USE["lab_calls"] >= LAB["calls"] or USE["lab_bytes"] >= LAB["bytes"]): why = f"자료실이 오늘 쓸 몫을 다 썼습니다 ({USE['lab_calls']:,}건). 한국 시각 자정에 다시 열립니다"
        elif lab and len(RECENT_LAB) >= LAB["minute"]: why = f"자료실 호출은 1분에 {LAB['minute']}건까지입니다. 잠시 뒤 다시"
        if why:
            USE["refused"] += 1
            raise KmaError(why)
        USE["calls"] += 1; RECENT.append(now)
        if lab: USE["lab_calls"] += 1; RECENT_LAB.append(now)
        USE["by"].setdefault(tag, [0, 0])[0] += 1


def spent(tag, size, lab=False):
    with USE_LOCK:
        USE["bytes"] += size
        if lab: USE["lab_bytes"] += size
        USE["by"].setdefault(tag, [0, 0])[1] += size
        _save()
