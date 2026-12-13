"""토스 허용 경로와 호출 상한."""
import re

# 문서의 묶음별 초당 한도 (2026-10-27 overview.md Rate Limits). 실제 값은 응답 머리로 덮어쓴다
DOC_LIMIT = {"AUTH": 5, "STOCK": 5, "STOCK_ALL": 1, "STOCK_TRADING_TREND": 10, "MARKET_INFO": 3, "MARKET_DATA": 15, "MARKET_DATA_CHART": 20,
             "RANKING": 5, "MARKET_INDICATOR": 10, "MARKET_INDICATOR_CHART": 5, "SECTOR": 5, "SECTOR_RANKING": 5}
SAFETY = 0.8  # 한도의 80% 빠르기로만
# 부를 수 있는 조회 주소 -> 묶음 (openapi.json 의 'Rate Limits Group'). 계좌·주문·조건주문은 넣지 않는다
ALLOWED = [(re.compile(p), g) for p, g in [
    (r"^/api/v1/(prices|orderbook|trades|price-limits)$", "MARKET_DATA"),
    (r"^/api/v1/candles$", "MARKET_DATA_CHART"),
    (r"^/api/v1/stocks$", "STOCK"),
    (r"^/api/v1/stocks/all$", "STOCK_ALL"),
    (r"^/api/v1/stocks/[A-Za-z0-9.\-]{1,20}/warnings$", "STOCK"),
    (r"^/api/v1/stocks/[A-Za-z0-9.\-]{1,20}/(investor-trading|program-trades|short-selling|credit-trades|securities-lending)$", "STOCK_TRADING_TREND"),
    (r"^/api/v1/(exchange-rate|market-calendar/KR|market-calendar/US)$", "MARKET_INFO"),
    (r"^/api/v1/rankings$", "RANKING"),
    (r"^/api/v1/market-indicators/prices$", "MARKET_INDICATOR"),
    (r"^/api/v1/market-indicators/[A-Za-z0-9_]{1,20}/investor-trading$", "MARKET_INDICATOR"),
    (r"^/api/v1/market-indicators/[A-Za-z0-9_]{1,20}/candles$", "MARKET_INDICATOR_CHART"),
    (r"^/api/v1/sectors/rankings$", "SECTOR_RANKING"),
    (r"^/api/v1/sectors(/[A-Za-z0-9_\-]{1,40}(/(stocks|etfs))?)?$", "SECTOR"),
]]
