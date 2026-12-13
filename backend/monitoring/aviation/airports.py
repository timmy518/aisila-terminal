"""공항 목록 위치 조회."""
import math

from monitoring.cache import cached
from monitoring.datasets.storage import read_set

def _near_airport(lon, lat):
    """그 자리에서 가장 가까운 공항의 ICAO 부호 (약 25km 안). 없으면 빈 글."""
    def make():
        grid = {}
        for a in read_set("airports")["rows"]: grid.setdefault((round(a[0] * 2), round(a[1] * 2)), []).append(a)
        return grid
    grid, best = cached("airport_grid", 86400, make), None
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for a in grid.get((round(lon * 2) + dx, round(lat * 2) + dy), ()):
                d = math.hypot((a[0] - lon) * math.cos(math.radians(lat)), a[1] - lat)
                if d < 0.23 and (best is None or d < best[0]): best = (d, a[4])
    return best[1] if best else ""
