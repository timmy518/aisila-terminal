"""종목·지수 검색 API."""
from research.search_global import add_global_listings
from research.search_names import add_local_names
from research.search_kr import add_korean_listings
import re
import time

from fastapi import APIRouter

from markets.names import NAMES
from news.scripts import RE_HANGUL

router = APIRouter()

SEARCH_CACHE = {}
@router.get("/search")
def search_symbols(q: str = "", scope: str = ""):
    """티커나 이름(영어·한국어)으로 종목을 찾는다. 기본은 미국 상장 종목, research는 국내 상장 종목도 포함한다.
    scope=all이면 차트용: 전 세계 주식·펀드·지수·선물·환율·크립토까지, 한글이면 국내 종목(네이버의 종목 이름 찾기)도 찾는다."""
    q, wide, research = q.strip()[:40], scope == "all", scope == "research"
    if not q: return {"rows": []}
    key = ("all:" if wide else "research:" if research else "") + q.lower()
    hit = SEARCH_CACHE.get(key)
    if hit and time.time() - hit[0] < 3600: return {"rows": hit[1]}
    rows, seen = [], set()
    numeric = bool(re.fullmatch(r"[0-9]{6}", q))
    names = {} if numeric else NAMES.get() or {}
    if RE_HANGUL.search(q) or (numeric and research):
        if wide or research:
            add_korean_listings(q, rows, seen)
        add_local_names(q, names, rows, seen, wide)
    else:
        add_global_listings(q, rows, seen, names, wide, research)
    if len(SEARCH_CACHE) > 500: SEARCH_CACHE.clear()
    SEARCH_CACHE[key] = (time.time(), rows)
    return {"rows": rows}
