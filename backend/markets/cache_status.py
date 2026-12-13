"""시장 캐시 수명 보고."""
from events.weekly import CALENDAR
from macro.assets import ASSETS
from macro.curve import CURVE
from macro.futures import FOMC
from macro.gauges import GAUGES
from macro.indicators import INDICATOR
from macro.liquidity import LIQUIDITY
from macro.meetings import FOMC_DATES
from macro.recession import RECESSION
from macro.sentiment import FEARGREED
from markets.constituents import CONSTITUENTS
from markets.heatmap import MAP
from markets.names import NAMES
from markets.quotes import QUOTES, SERIES
from markets.sectors import SECTOR
from markets.tape_kr import TAPE_KR
from markets.tape_us import TAPE
from news.service import NEWS


def cache_status(now):
    caches = [QUOTES, *SERIES.values(), SECTOR, CONSTITUENTS, MAP, TAPE, TAPE_KR, INDICATOR, FOMC_DATES, FOMC, GAUGES, CURVE, LIQUIDITY, RECESSION, FEARGREED, ASSETS, NAMES, CALENDAR, NEWS]
    status = {c.name: {"age_sec": round(now - c.ts) if c.ts else None, "ttl_sec": c.ttl(), "error": c.error, **({"saved_age_sec": round(now - c.saved)} if c.saved else {})} for c in caches}
    return status
