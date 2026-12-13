"""비트코인 상대 수익률."""
from regional.crypto.daily import binance_daily
from regional.crypto.percentile import rank
from regional.crypto.prices import mean, year


def crowding(close):
    alts = [[c for c, _ in binance_daily(sym)] for sym in ("ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT")]
    n = min(len(close), *(len(a) for a in alts))
    b, alts = close[-n:], [a[-n:] for a in alts]
    rel = [(b[i] / b[i - 30] - 1) - mean([a[i] / a[i - 30] - 1 for a in alts]) for i in range(30, n)]
    return rank(rel[-1], year(rel), invert=True)
