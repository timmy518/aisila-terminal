"""국내 지도 업종 구성."""
from kmap.unclassified import outside_caps
from kmap.universe import common_stocks
from kmap.members import sector_members
import time

import toss

SECT = {"data": None, "busy": False, "error": None, "tried": 0.0, "progress": ""}


def build_sectors():
    """토스 섹터 목록 → 대·중분류마다 구성 주식(국내) → 종목별 소속·시가총액. 코스피·코스닥 보통주 목록. 섹터에 없는 종목의 시가총액."""
    secs = (toss.get("/api/v1/sectors") or {}).get("sectors") or []
    by_id = {str(s.get("sectorId")): s for s in secs if s.get("sectorId") is not None}
    want = [s for s in secs if s.get("depth") in (0, 1)]
    members, sizes = sector_members(want, SECT)
    universe = common_stocks(SECT)
    extra = outside_caps(universe, members, SECT)
    sectors = {sid: {"name": by_id[sid].get("name") or sid, "depth": by_id[sid].get("depth"), "parent": str(by_id[sid].get("parentSectorId") or ""),
                     "n": sizes.get(sid, [0, 0])[0], "cap": sizes.get(sid, [0, 0])[1]} for sid in by_id}
    return {"ts": time.time(), "sectors": sectors, "members": members, "universe": universe, "extra_caps": extra}
