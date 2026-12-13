"""일본 쓰나미 발표 조회와 재사용."""
import time

from coastal.japan.client import HTTP, TSU_LIST
from coastal.japan.combine import combine
from coastal.japan.extent import apply_extent
from coastal.japan.latest import latest
from coastal.japan.state import CACHE, LOCK

def tsunami_state():
    """지금 발령 중인 것(30초 보관). 지진마다 마지막 VTSE41 의 살아 있는 구역을 모아, 구역이 겹치면 센 쪽"""
    with LOCK:
        at, st = CACHE["state"]
        if st is not None and time.time() - at < 30: return st
        st = {"areas": [], "obs": [], "offshore": [], "estimate": [], "events": [], "level": 0, "key": "", "bbox": None, "east_key": "", "east_bbox": None, "error": "", "at": int(time.time())}
        try:
            lst = HTTP.get(TSU_LIST, timeout=12).json()
        except Exception as e:
            st["error"] = f"기상청 쓰나미 목록을 받지 못했습니다 ({type(e).__name__})"
            CACHE["state"] = (time.time() - 20, st); return st
        last = latest(lst)
        best = combine(st, last)
        apply_extent(st, best)
        CACHE["state"] = (time.time(), st)
        return st
