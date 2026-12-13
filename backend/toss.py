"""토스증권 시세 전용 API와 작업 등록.

HTTP 요청은 broker.client를 통해 한도와 허용 경로를 확인한다.
인증 설정은 보관함에서 읽고, 시세 수집은 서버 시작 시에만 등록한다.
"""
from fastapi import APIRouter

from broker.client import get
from broker.config import conf
from broker.diagnostics import router as diagnostics
from broker.errors import TossError
from broker.probe import router as probe
from broker.response import iso_ms
from broker.settings import router as settings
from broker.subscriptions import kr_live_codes
from broker.workers import register_workers

__all__ = ["TossError", "conf", "get", "iso_ms", "kr_live_codes", "register_workers", "router"]

router = APIRouter(prefix="/api/mkt/toss")
router.include_router(settings)
router.include_router(diagnostics)
router.include_router(probe)
