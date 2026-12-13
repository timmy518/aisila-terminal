"""펀딩비 심리 지표."""
from regional.crypto.percentile import rank
from regional.crypto.prices import mean
from regional.http import get


def funding():
    f = [float(x["fundingRate"]) for x in get("https://fapi.binance.com/fapi/v1/fundingRate?symbol=BTCUSDT&limit=1000", timeout=15).json()]
    week = [mean(f[i - 20:i + 1]) for i in range(20, len(f))]  # 8시간마다 한 번이라 21번이 7일
    return rank(week[-1], week)
