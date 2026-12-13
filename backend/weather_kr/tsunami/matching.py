"""기상청 지진해일 지역과 통보문 연결."""
from weather_kr.tsunami.coast import tsu_places
from weather_kr.tsunami.levels import TSU_CAT
from weather_kr.tsunami.policy import TSU_MSG_GAP
from weather_kr.tsunami.state import TSU


def match_bulletin(r, cur):
    areas, msg = [], None
    if cur:
        for cat, cl, what in TSU_CAT:
            for word, lon, lat in tsu_places(r.get(cat)):
                areas.append({"cat": cat, "lvl": cl, "what": what, "zone": word, "lon": lon, "lat": lat})
        near = sorted((m for m in TSU["msgs"] if m.get("tm") and abs(m["tm"] - r["issued"]) <= TSU_MSG_GAP), key=lambda m: abs(m["tm"] - r["issued"]))
        msg = near[0] if near else None
    return areas, msg
