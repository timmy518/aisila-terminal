"""항공 이력 구간 조립."""
import re
import time
from concurrent.futures import ThreadPoolExecutor

from fastapi import HTTPException

from monitoring.aviation.airports import _near_airport
from monitoring.aviation.history import _trace_day
from monitoring.cache import cached
from monitoring.records import num

def past_legs(hexid):
    """지난 엿새 동안의 비행을 하나씩 나눈 목록 (새것부터). 각 항목: 출발·도착 공항 부호, 시작·끝 시각, 편명, 지나간 길."""
    def make():
        with ThreadPoolExecutor(max_workers=3) as pool: days = list(pool.map(lambda back: _trace_day(hexid, back), range(6)))
        points, seen = [], set()
        for p in sorted((p for day in days for p in day), key=lambda p: p[0]):
            if int(p[0]) not in seen:
                seen.add(int(p[0])); points.append(p)
        legs, cur = [], []
        for p in points:
            if cur and (p[4] & 2 or p[0] - cur[-1][0] > 1800):  # 항적 파일의 '새 구간' 표시이거나 30분 넘게 끊겼으면 다른 비행
                legs.append(cur); cur = []
            cur.append(p)
        if cur: legs.append(cur)
        low = lambda p: p[3] == "ground" or (isinstance(p[3], (int, float)) and p[3] < 6000)  # 공항 가까이(낮은 고도)인가
        name = lambda leg: next((p[5] for p in leg if p[5]), "")
        joined = []  # 수신소가 없는 구간에서 끊긴 조각들은 한 비행으로 잇는다: 앞 조각이 높은 데서 끝나고 뒤 조각이 높은 데서 시작하며 편명이 같을 때
        for leg in legs:
            prev = joined[-1] if joined else None
            if prev and not low(prev[-1]) and not low(leg[0]) and leg[0][0] - prev[-1][0] < 14 * 3600 and (not name(prev) or not name(leg) or name(prev) == name(leg)): prev.extend(leg)
            else: joined.append(list(leg))
        out, now = [], time.time()
        for leg in joined:
            air = [p for p in leg if p[3] != "ground"]
            if len(air) < 8 or leg[-1][0] - leg[0][0] < 300: continue
            step = max(1, len(leg) // 400)
            out.append({"from": _near_airport(leg[0][2], leg[0][1]) if low(leg[0]) else "", "to": _near_airport(leg[-1][2], leg[-1][1]) if low(leg[-1]) else "", "start": int(leg[0][0]), "end": int(leg[-1][0]),
                        "cs": next((p[5] for p in leg if p[5]), ""), "now": now - leg[-1][0] < 600 and leg[-1][3] != "ground", "path": [[round(p[2], 4), round(p[1], 4)] for p in leg[::step]] + [[round(leg[-1][2], 4), round(leg[-1][1], 4)]]})
        return sorted(out, key=lambda f: -f["start"])[:30]
    return cached(f"legs:{hexid}", 600, make)


def live_track(q):
    """지난 비행 하나의 길: 목록(past_legs)에서 그 시각이 들어 있는 비행을 찾아 준다."""
    hexid, at = re.sub(r"[^0-9a-fA-F]", "", q.get("hex", ""))[:6].lower(), int(num(q.get("time"), 0))
    if not hexid: raise HTTPException(status_code=400, detail="식별번호가 없습니다")
    leg = next((f for f in past_legs(hexid) if f["start"] <= at <= f["end"]), None)
    return {"track": leg["path"] if leg else []}
