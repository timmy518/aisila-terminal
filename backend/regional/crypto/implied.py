"""내재변동성 심리 지표."""
import time

from regional.crypto.percentile import rank
from regional.crypto.prices import year
from regional.http import get


def implied():
    now = int(time.time() * 1000)
    d = get(f"https://www.deribit.com/api/v2/public/get_volatility_index_data?currency=BTC&start_timestamp={now - 400 * 86400000}&end_timestamp={now}&resolution=1D", timeout=15).json()["result"]["data"]
    v = [x[4] for x in d]
    return rank(v[-1], year(v), invert=True)
