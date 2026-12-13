"""공항별 이용 현황."""
import math

from monitoring.aviation.overview import live_world
from monitoring.cache import cached
from monitoring.datasets.storage import read_set
from monitoring.records import table

def live_hot_airports(q):
    """공항 둘레 25해리 안에서 1만 피트 아래로 떠 있는 항공기 수와 땅에 있는 수 (전 세계 한 장으로 센다)."""
    world = live_world(q)
    def make():
        grid = {}
        for r in world["rows"]:
            if r[11] or r[3] < 10000: grid.setdefault((round(r[0]), round(r[1])), []).append(r)
        rows = []
        for a in read_set("airports")["rows"]:
            gx, gy, air, ground, wide = round(a[0]), round(a[1]), 0, 0, 0.42 / max(0.2, math.cos(math.radians(a[1])))
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for r in grid.get((gx + dx, gy + dy), ()):
                        if abs(r[1] - a[1]) < 0.42 and abs(r[0] - a[0]) < wide:
                            if r[11]: ground += abs(r[1] - a[1]) < 0.06
                            else: air += 1
            if air + ground >= 4: rows.append([a[0], a[1], a[2], a[3] or a[4], air, ground, air + ground])
        rows.sort(key=lambda r: -r[6])
        return table(["lon", "lat", "name", "iata", "air", "ground", "n"], rows[:200], ts=world.get("ts"), every=max(60, world.get("every") or 60))
    return cached(f"hot_airports:{world.get('ts')}", 600, make)
