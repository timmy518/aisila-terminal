"""소셜 검색·노출 API."""
from social.display import display_posts
from social.counts import post_counts
from social.search import select_posts

from fastapi import APIRouter

from markets.settings import settings
from social.service import SOCIAL
from translation.engines import TR, _tr_configured, _tr_ready

router = APIRouter()

@router.get("/news/social")
def get_social(grp: str = "", plat: str = "", q: str = "", limit: int = 1000, tr: int = 150):
    """뉴스 탭 '소셜·OSINT'(10-27): 소셜 계정 글만(최근 48시간). 계정이 수천 곳이라 서버에서 거른다 —
    grp: 묶음(쉼표로 여러 개, 비면 전부) · plat: bsky·truth·rss(비면 전부) · q: 낱말(글·번역·계정 이름, |로 여러 개) · limit: 최신 몇 건(최대 1,000).
    tr: 번역할 글 수 — 화면에 띄워진 위쪽 글만 번역한다(사용자 "화면에 띄워지는건들만 하도록해"). 화면이 내려 볼수록 늘려서 다시 묻는다.
    counts: 계정 수·글 있는 계정·오류 계정·전체 글·조건에 맞는 글·묶음별·출처별 글 수"""
    items = SOCIAL.get() or []
    matched, picked = select_posts(items, grp, plat, q, limit)
    counts = post_counts(items, matched)
    conf = settings()
    if not _tr_configured(conf): return {"ts": SOCIAL.ts, "items": picked, "counts": counts, "translating": False}
    out, missing = display_posts(picked, tr)
    return {"ts": SOCIAL.ts, "items": out, "counts": counts, "translating": (TR["busy"] or bool(_tr_ready(conf))) and missing}
