"""시장 시세와 일·주봉 캐시."""
from datetime import datetime, timezone

from markets.cache import Cache
from markets.series import _closes, _thin
from markets.spark import yahoo_spark
from markets.universe import ALL_SYMBOLS

def quote_ttl():
    """시세 갱신 주기(초). 주말에는 크립토 말고는 움직이지 않으므로 느리게 돈다."""
    utc = datetime.now(timezone.utc)
    weekend = utc.weekday() == 5 or (utc.weekday() == 6 and utc.hour < 21)  # 금요일 마감 ~ 일요일 선물 개장 (UTC 근사)
    return 60 if weekend else 10


def load_quotes():
    out = {}
    for sym, v in yahoo_spark(ALL_SYMBOLS, "1d", "5m").items():
        closes = _closes(v)
        out[sym] = {
            "price": v.get("fulldayPrice") or (closes[-1] if closes else None),
            "prev": v.get("previousClose") or v.get("chartPreviousClose"),
            "spark": _thin(closes),
        }
    return out


def load_daily():
    return {sym: _thin(_closes(v)) for sym, v in yahoo_spark(ALL_SYMBOLS, "3mo", "1d").items()}


def load_weekly():
    return {sym: _thin(_closes(v)) for sym, v in yahoo_spark(ALL_SYMBOLS, "1y", "1wk").items()}


QUOTES = Cache("시세", load_quotes, quote_ttl)
SERIES = {"1d": Cache("일봉", load_daily, 900), "1wk": Cache("주봉", load_weekly, 3600)}
