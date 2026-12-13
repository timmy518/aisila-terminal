"""국내 지도 실시간 상태 API."""
from fastapi import APIRouter

from kmap.clock import _kr_open, _ms_day, _today
from kmap.coverage import _live_info
from kmap.state import LIVE, TICKS, TOSS_LAST
from kmap.viewers import _viewing

router = APIRouter()

@router.get("/kmap/live")
def get_kmap_live():
    """실시간 점검용 (11-06): 보는 지도 · 장 시간 · 지도 종목 가운데 토스 실시간 연결로 받는 수 · 현재가 조회 상태 · 지도 전용 줄 (토스를 부르지 않는다)"""
    views = _viewing()
    stocks = [{"sym": sym[:6]} for idx in views for _, sym in LIVE["syms"].get(idx) or []]
    return {"viewing": list(views), "open": _kr_open(), "map_syms": len(stocks), "rows_sent": LIVE["rows"],
            "ticks": {"seq": TICKS["seq"], "kept": len(TICKS["rows"]), "waiting": TICKS["waiting"], "toss_today": sum(1 for p, ms in list(TOSS_LAST.values()) if _ms_day(ms) == _today())},
            **_live_info(stocks)}
