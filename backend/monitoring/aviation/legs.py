"""항공 이력 구간 조립."""
from monitoring.aviation.history_summary import summarize_intervals
from monitoring.aviation.history_join import join_intervals
from monitoring.aviation.history_intervals import split_intervals
from monitoring.aviation.history_points import ordered_points
import re
from concurrent.futures import ThreadPoolExecutor

from fastapi import HTTPException

from monitoring.aviation.history import _trace_day
from monitoring.cache import cached
from monitoring.records import num

def past_legs(hexid):
    """지난 엿새 동안의 비행을 하나씩 나눈 목록 (새것부터). 각 항목: 출발·도착 공항 부호, 시작·끝 시각, 편명, 지나간 길."""
    def make():
        with ThreadPoolExecutor(max_workers=3) as pool: days = list(pool.map(lambda back: _trace_day(hexid, back), range(6)))
        points = ordered_points(days)
        legs = split_intervals(points)
        joined = join_intervals(legs)
        return summarize_intervals(joined)
    return cached(f"legs:{hexid}", 600, make)


def live_track(q):
    """지난 비행 하나의 길: 목록(past_legs)에서 그 시각이 들어 있는 비행을 찾아 준다."""
    hexid, at = re.sub(r"[^0-9a-fA-F]", "", q.get("hex", ""))[:6].lower(), int(num(q.get("time"), 0))
    if not hexid: raise HTTPException(status_code=400, detail="식별번호가 없습니다")
    leg = next((f for f in past_legs(hexid) if f["start"] <= at <= f["end"]), None)
    return {"track": leg["path"] if leg else []}
