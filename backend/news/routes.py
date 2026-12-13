"""뉴스 검색·노출 API."""
from news.visibility import visible_headlines
from news.search import select_items

from fastapi import APIRouter

from markets.settings import settings
from news.service import NEWS
from translation.engines import TR, _tr_configured, _tr_ready
from translation.service import translations_for

router = APIRouter()

@router.get("/news")
def get_news(scope: str = "market", q: str = "", limit: int = 0):
    """scope=market(기본): 시장 탭용. scope=all: '뉴스' 탭용, 연예·스포츠와 국내 일반 기사까지 주제와 관계없이 전부.
    q: 제목(번역 포함)·매체 이름에서 찾을 낱말, |로 여러 개, 대소문자 무시 (화면의 낱말 감시가 1분마다 부른다 — 걸린 것만 주므로 가볍다).
    limit: 돌려줄 최대 건수. scope=all에서 3,000을 넘기면 서버가 모아 둔 하루치 전부에서 준다 (최대 15,000)"""
    items = NEWS.get() or []
    items = select_items(items, scope, q, limit)
    conf = settings()
    if not _tr_configured(conf): return {"ts": NEWS.ts, "items": items, "translating": False}
    done = translations_for([i["title"] for i in items if i["lang"] != "ko"])
    working = TR["busy"] or bool(_tr_ready(conf))  # 번역이 돌고 있거나 바로 돌 수 있는 상태
    out, missing = visible_headlines(items, done, working)
    return {"ts": NEWS.ts, "items": out, "translating": working and bool(missing)}
