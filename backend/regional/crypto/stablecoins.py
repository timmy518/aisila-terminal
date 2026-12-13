"""스테이블코인 심리 지표."""
from datetime import datetime, timezone

from regional.crypto.percentile import rank
from regional.crypto.prices import year
from regional.http import get
from regional.memo import memo


def stable():
    pts = memo("llama_stables", 3600, lambda: [(datetime.fromtimestamp(int(x["date"]), timezone.utc).strftime("%Y%m%d"), float(x["totalCirculatingUSD"]["peggedUSD"])) for x in get("https://stablecoins.llama.fi/stablecoincharts/all", timeout=20).json()][-400:])
    v = [x for _, x in pts]
    g = [v[i] / v[i - 30] - 1 for i in range(30, len(v))]
    return rank(g[-1], year(g))
