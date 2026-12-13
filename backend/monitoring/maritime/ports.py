"""항구별 이용 현황."""
import math
import time

from monitoring.datasets.storage import read_set
from monitoring.maritime.records import AIS
from monitoring.records import table

def live_hot_ports(q):
    """항구 둘레(약 7해리)에 있는 배의 수. 선박 흐름(열쇠)으로 받아 둔 것을 센다."""
    now, grid = time.time(), {}
    for s in list(AIS["ships"].values()):
        if "lat" in s and now - s["t"] < 2700: grid.setdefault((round(s["lon"] * 4), round(s["lat"] * 4)), []).append(s)
    rows = []
    for p in read_set("ports")["rows"]:
        gx, gy, near, still = round(p[0] * 4), round(p[1] * 4), 0, 0
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for s in grid.get((gx + dx, gy + dy), ()):
                    if abs(s["lat"] - p[1]) < 0.12 and abs(s["lon"] - p[0]) < 0.12 / max(0.2, math.cos(math.radians(p[1]))): near += 1; still += s.get("sog", 0) < 0.5
        if near >= 5: rows.append([p[0], p[1], p[2], p[3], near, still])
    rows.sort(key=lambda r: -r[4])
    return table(["lon", "lat", "name", "country", "ships", "stopped"], rows[:250], stream=AIS["state"])
