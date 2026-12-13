"""시장 계량기."""
from datetime import datetime, timezone

from markets.cache import Cache
from markets.refresh import map_ttl
from markets.series import _closes
from markets.spark import yahoo_spark

GAUGE_SYMBOLS = ["SPY", "QQQ", "SPXT", "EFA", "EEM", "XLY", "XLP", "HYG", "IEF"]


def load_gauges():
    raw = yahoo_spark(GAUGE_SYMBOLS, "6mo", "1d")
    closes = {s: _closes(raw.get(s, {})) for s in GAUGE_SYMBOLS}
    if any(len(c) < 61 for c in closes.values()): raise RuntimeError("계량기용 시세 부족")
    ret = lambda s, n: round((closes[s][-1] / closes[s][-1 - n] - 1) * 100, 2)
    ratio = lambda a, b: [round(x / y, 4) for x, y in zip(closes[a][-60:], closes[b][-60:])]
    stamps = raw["SPY"].get("timestamp") or []
    asof = datetime.fromtimestamp(stamps[-1], timezone.utc).date().isoformat() if stamps else None  # 마지막 거래일
    return {"asof": asof, "ret": {s: {"d1": ret(s, 1), "d20": ret(s, 20)} for s in GAUGE_SYMBOLS},
            "spark": {"tech": ratio("QQQ", "SPXT"), "consumer": ratio("XLY", "XLP"), "credit": ratio("HYG", "IEF"), "global": ratio("SPY", "EFA")}}


GAUGES = Cache("계량기", load_gauges, lambda: 300 if map_ttl() == 120 else 1800)
