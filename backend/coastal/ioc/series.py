"""국제 조위 관측 시계열."""
from datetime import datetime, timedelta, timezone

from coastal.ioc.interpolation import interpolate
from coastal.ioc.provider import get
from coastal.ioc.readings import minute_readings

def series(st, minutes):
    """→ (1분 칸 목록 cm — 빈칸은 None, 마지막 값의 시각 epoch). 6분 안쪽 빈칸은 앞뒤를 선으로 잇는다"""
    now = datetime.now(timezone.utc)
    q = {"timestart": (now - timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M"), "timestop": now.strftime("%Y-%m-%dT%H:%M"), "limit": 150000}
    if st.get("sensor"): q["includesensors[]"] = st["sensor"]
    rows = get(f"/stations/{st['code']}/data", q)
    m = minute_readings(rows)
    return interpolate(m)
