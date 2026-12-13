"""기상청 지진해일 표시 발표 선택."""
from weather_kr.tsunami.levels import tsu_level
from weather_kr.tsunami.state import TSU
from weather_kr.tsunami.times import tsu_current


def current(need, now):
    r = None if need else (TSU["recs"] or [None])[0]
    h, later = (None if need else TSU.get("hold")), None
    if h and r and tsu_current(h, now) and tsu_level(r) == 1 and r["issued"] >= h["issued"]:
        later, r = r, h  # 해제 발표 전에 올라온 정보(관측정보 등)는 특보를 덮지 않는다
    cur = tsu_current(r, now)
    lvl = tsu_level(r) if cur else -1
    return r, later, cur, lvl
