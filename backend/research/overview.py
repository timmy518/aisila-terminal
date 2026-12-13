"""종목 요약·분석 API."""
from fastapi import APIRouter

from research.analyst import load_stock_analyst
from research.cache import stock_cached
from research.korean import research_symbol
from research.summary import load_stock_summary

router = APIRouter()

@router.get("/stock/{sym}")
def get_stock(sym: str):
    return stock_cached("요약", research_symbol(sym), load_stock_summary, 30)


@router.get("/stock/{sym}/analyst")
def get_stock_analyst(sym: str):
    return stock_cached("애널리스트", research_symbol(sym), load_stock_analyst, 3 * 3600)  # TipRanks를 종목당 3시간에 한 번만 부르게
