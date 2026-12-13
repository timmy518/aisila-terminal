"""기상청 API허브 자료실과 관제 레이어의 연결 지점.

atlas가 attach로 설정과 캐시 함수를 연결하고 LIVE와 router를 등록한다.
weather_kr.hub에서 외부 요청을 처리하고 quota 및 ledger에서 사용량을 관리한다.
관측 자료 해석은 observations, 요청은 sources, 지진해일 발표 처리는 tsunami에 둔다.
"""
from fastapi import APIRouter

from weather_kr.call_route import router as weather_kr_call_route
from weather_kr.catalog_route import router as weather_kr_catalog_route
from weather_kr.clock import kst_now, ymd
from weather_kr.errors import KmaError
from weather_kr.hooks import attach, conf
from weather_kr.hub import hub_text
from weather_kr.item_route import router as weather_kr_item_route
from weather_kr.observations.quakes import parse_eqk
from weather_kr.registry import LIVE
from weather_kr.transport import T01
from weather_kr.tsunami.routes import router as tsunami_routes
from weather_kr.tsunami.service import tsunami_state
from weather_kr.usage import usage
from weather_kr.usage_route import router as weather_kr_usage_route

__all__ = [
    "KmaError",
    "LIVE",
    "T01",
    "attach",
    "conf",
    "hub_text",
    "kst_now",
    "parse_eqk",
    "router",
    "tsunami_state",
    "usage",
    "ymd",
]

router = APIRouter(prefix="/kma")
router.include_router(weather_kr_usage_route)
router.include_router(weather_kr_catalog_route)
router.include_router(weather_kr_item_route)
router.include_router(weather_kr_call_route)
router.include_router(tsunami_routes)
