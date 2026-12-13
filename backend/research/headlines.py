"""종목 기사 API."""
from fastapi import APIRouter

from markets.settings import settings
from research.cache import stock_cached
from research.korean import research_symbol
from research.news import load_stock_news
from translation.engines import TR, _tr_configured, _tr_ready
from translation.service import translations_for

router = APIRouter()

@router.get("/stock/{sym}/news")
def get_stock_news(sym: str):
    items = stock_cached("뉴스", research_symbol(sym), load_stock_news, 300)
    titles = [i["title"] for i in items if i["lang"] == "en"]
    conf = settings()
    on = _tr_configured(conf)
    done = translations_for(titles) if on else {}  # 종목을 열었을 때만 그 종목 뉴스 제목을 번역한다
    working = on and (TR["busy"] or bool(_tr_ready(conf)))
    return {"items": [{**i, "ko": done[i["title"]]} if i["title"] in done else i for i in items],
            "translating": working and any(t not in done for t in titles)}
