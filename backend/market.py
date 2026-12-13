"""시장 대시보드(P1) 데이터 API: 시세, 섹터, 공포·탐욕, 경제일정, 뉴스.

외부 호출은 모두 캐시를 거친다. 화면을 보는 사람이 없으면 외부 요청도 나가지 않는다.
"""
from markets.status import router as markets_status
from streaming.candles import router as streaming_candles
from streaming.routes import router as streaming_routes
from research.headlines import router as research_headlines
from research.volume_routes import router as research_volume_routes
from research.disclosures import router as research_disclosures
from research.overview import router as research_overview
from research.search import router as research_search
from research.ratings import router as research_ratings
from translation.routes import router as translation_routes
from social.routes import router as social_routes
from news.routes import router as news_routes
from events.routes import router as events_routes
from macro.routes import router as macro_routes
from markets.routes import router as markets_routes
import threading

from fastapi import APIRouter

from events.service import calendar_data
from translation.engines import TR, _tr_configured
from social.service import SOCIAL
from news.sources.schedule import FAST, NORMAL, SLOW
from news.sources.search import GN_AR, GN_JA, GN_KO, GN_Q_CRYPTO, GN_Q_KO_CRYPTO, GN_Q_KO_FLASH, GN_Q_KO_MARKET, GN_Q_MARKET, GN_Q_WORLD, GN_RU, GN_ZH_CN, GN_ZH_TW, gn_search
from news.catalog import include_local_sources
from translation.continuous import _translate_always

router = APIRouter(prefix="/api/mkt")

# 실사용 전용 피드는 공개 카탈로그에서 제외한다.
include_local_sources([
    # 964 RSS는 접근값이 포함되어 제외한다.
])

# ---------------------------------------------------------------- 시세 (Yahoo)

# ---------------------------------------------------------------- 시장 지도 (S&P 500 종목별)

# ---------------------------------------------------------------- 미국주식 체결 테이프 (예비 경로)

# ---------------------------------------------------------------- 매크로 (P3): 경제지표, 금리 전망, 계량기

# ---------------------------------------------------------------- 공포·탐욕

# ---------------------------------------------------------------- 경제일정 (이번 주, 미국)

# ---------------------------------------------------------------- 달력: 경제일정·실적 발표·배당락·액면분할 (나스닥 일정표 · 배당락·분할은 Massive 로 보탬)

# ---------------------------------------------------------------- 한국어 종목명 (네이버 해외주식 목록)

# ---------------------------------------------------------------- 진단 점수 기록 (NAS에 CSV로 쌓는다)

# ---------------------------------------------------------------- 뉴스 제목 번역 (서버 쪽, 선택 사항)

# ---------------------------------------------------------------- 뉴스 (RSS, 제목과 링크만)



# ---------------------------------------------------------------- 소셜·오픈소스 정보 계정 (뉴스 탭 '소셜·OSINT')
# 사이트 키는 목록 주소의 호스트다 — 블루스카이는 'bsky.app'(counts.throttle 에도 그렇게 보임)이지만 실제 요청은 public.api.bsky.app 로 간다(BSKY_API). 줄 세우기·간격·멈춤 모두 같은 키라 서로 맞는다


# ---------------------------------------------------------------- 엔드포인트




router.include_router(markets_routes)

router.include_router(events_routes)

router.include_router(macro_routes)







router.include_router(news_routes)

router.include_router(social_routes)

router.include_router(translation_routes)

# ================================================================ 종목 상세 (종목 탭)
# 종목 하나의 시세·애널리스트·공매도·내부자·공시·뉴스·장중 거래량·옵션 체인. 화면이 종목을 열 때만 받고, 종목별로 잠깐씩 기억해 둔다.

router.include_router(markets_status)

router.include_router(research_ratings)

router.include_router(research_search)

router.include_router(research_overview)

router.include_router(research_disclosures)

router.include_router(research_volume_routes)

from options.routes import router as options_router
router.include_router(options_router)


router.include_router(research_headlines)

router.include_router(streaming_routes)

router.include_router(streaming_candles)

# 랩 탭과 지역 매크로·관제의 경로 등록은 app_routes에서 담당한다.
