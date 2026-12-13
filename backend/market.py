"""Market routes and per-deployment subscriptions. Workers start via market_jobs."""
from fastapi import APIRouter

from events.routes import router as events_routes
from macro.routes import router as macro_routes
from markets.routes import router as markets_routes
from markets.status import router as markets_status
from news.catalog import include_local_sources
from news.routes import router as news_routes
from options.routes import router as options_router
from research.disclosures import router as research_disclosures
from research.headlines import router as research_headlines
from research.overview import router as research_overview
from research.ratings import router as research_ratings
from research.search import router as research_search
from research.volume_routes import router as research_volume_routes
from social.routes import router as social_routes
from streaming.candles import router as streaming_candles
from streaming.routes import router as streaming_routes
from translation.routes import router as translation_routes

router = APIRouter(prefix="/api/mkt")

# 실사용 전용 구독은 공개 목록과 분리한다.
include_local_sources([
    # 964 RSS는 접근값이 포함되어 제외한다.
])

router.include_router(markets_routes)
router.include_router(events_routes)
router.include_router(macro_routes)
router.include_router(news_routes)
router.include_router(social_routes)
router.include_router(translation_routes)
router.include_router(markets_status)
router.include_router(research_ratings)
router.include_router(research_search)
router.include_router(research_overview)
router.include_router(research_disclosures)
router.include_router(research_volume_routes)
router.include_router(options_router)
router.include_router(research_headlines)
router.include_router(streaming_routes)
router.include_router(streaming_candles)
