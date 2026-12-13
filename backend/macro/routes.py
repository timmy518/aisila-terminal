"""매크로·시장 심리 API."""
from concurrent.futures import ThreadPoolExecutor

from fastapi import APIRouter

from macro.assets import ASSETS
from macro.breadth import market_breadth
from macro.curve import CURVE
from macro.diagnosis import _diagnose
from macro.futures import FOMC
from macro.gauges import GAUGES
from macro.history import record_score, score_history
from macro.indicators import INDICATOR
from macro.liquidity import LIQUIDITY
from macro.recession import RECESSION
from macro.sentiment import FEARGREED
from markets.heatmap import MAP
from markets.sectors import SECTOR

router = APIRouter()

@router.get("/macro")
def get_macro():
    # 소스가 여럿이라 차례로 받으면 첫 로딩이 30초 가까이 걸린다. 한꺼번에 받는다
    parts = [INDICATOR, FOMC, GAUGES, MAP, CURVE, LIQUIDITY, RECESSION, FEARGREED, ASSETS, SECTOR]
    with ThreadPoolExecutor(max_workers=len(parts)) as pool:
        indicators, fomc, gauges, stocks, curve, liquidity, recession, feargreed, assets, sectors = pool.map(lambda cache: cache.get(), parts)
    breadth = market_breadth(stocks)
    score = {period: _diagnose(fomc, gauges, breadth, indicators, period) for period in ("d1", "d20")}
    record_score(score, gauges, breadth, fomc, indicators)
    return {"indicators": indicators, "fomc": fomc, "gauges": gauges, "breadth": breadth, "score": score,
            "curve": curve, "liquidity": liquidity, "recession": recession, "feargreed": feargreed,
            "assets": (assets or {}).get("assets"), "vol": (assets or {}).get("vol"), "sectors": sectors, "history": score_history(),
            # 새로 받지 못하는 칸: {칸: {error, saved}} — 화면이 '○○ 중 · ○월 ○일 ○시에 받아 둔 값'(값이 있으면) 또는 까닭(값이 없으면)을 띄운다
            "stale": {k: s for k, c in (("indicators", INDICATOR), ("curve", CURVE), ("liquidity", LIQUIDITY), ("recession", RECESSION)) for s in [c.stale()] if s}}


@router.get("/feargreed")
def get_feargreed():
    return FEARGREED.get() or {"stock": None, "crypto": None}
