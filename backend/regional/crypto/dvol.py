"""데리비트 변동성 지수."""
from regional.formats import sign
from regional.http import get
from regional.memo import memo


def dvol(cur, name, now):
    d = memo("dvol_" + cur, 600, lambda: get(f"https://www.deribit.com/api/v2/public/get_volatility_index_data?currency={cur}&start_timestamp={now - 120 * 86400000}&end_timestamp={now}&resolution=1D").json()["result"]["data"])
    v = [x[4] for x in d]
    return [{"name": f"{name} 내재변동성 (DVOL)", "value": f"{v[-1]:.1f}", "chg": sign(v[-1] - v[-2], 1), "cls": "flat", "note": "옵션 가격에 담긴 앞으로 30일의 예상 변동성, 연율 % (데리비트). 주식의 VIX에 해당", "spark": [round(x, 2) for x in v]}]
