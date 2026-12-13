"""국내 지도 업종 통계 API."""
from fastapi import APIRouter

from kmap.sector_cache import ensure_sectors
from kmap.sector_source import SECT

router = APIRouter()

@router.get("/kmap/sectors")
def get_kmap_sectors():
    """업종 자료 점검용: 섹터 수·종목 수·여러 섹터에 든 종목 수 (대표 업종 고르는 규칙을 손볼 때 본다)"""
    ensure_sectors()
    data = SECT["data"]
    if not data: return {"building": SECT["busy"], "progress": SECT["progress"], "error": SECT["error"]}
    secs, members = data["sectors"], data["members"]
    multi = [len(m["d1"]) for m in members.values()]
    return {"ts": data.get("ts"), "sectors": {"depth0": sum(1 for s in secs.values() if s["depth"] == 0), "depth1": sum(1 for s in secs.values() if s["depth"] == 1),
            "depth2": sum(1 for s in secs.values() if s["depth"] == 2)}, "members": len(members), "universe": {k: len(v) for k, v in data["universe"].items()},
            "extra_caps": len(data.get("extra_caps") or {}), "d1_per_stock": {str(k): multi.count(k) for k in sorted(set(multi))},
            "top_depth0": sorted(([s["name"], s["n"], round(s["cap"])] for s in secs.values() if s["depth"] == 0), key=lambda x: -x[2])[:30],
            "building": SECT["busy"], "error": SECT["error"]}
