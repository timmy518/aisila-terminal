"""선박 위치 기록의 간격과 보관 한도."""
from array import array


def extend_trail(ship, now):
    trail = ship.get("trail")  # 지나온 길: 2분에 한 점씩, 많아야 45점 (정수 셋씩: 경도·위도×1만, 시각)
    if ship["sog"] >= 1 and (trail is None or now - trail[-1] >= 120):
        if trail is None: trail = ship["trail"] = array("i")
        trail.extend((int(ship["lon"] * 10000), int(ship["lat"] * 10000), int(now)))
        if len(trail) > 135: del trail[:3]
