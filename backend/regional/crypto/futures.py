"""바이낸스 선물 통계."""
from regional.formats import cls, sign, usd
from regional.http import get


fapi = "https://fapi.binance.com/"


def funding(sym, name):
    rate = float(get(fapi + f"fapi/v1/premiumIndex?symbol={sym}").json()["lastFundingRate"]) * 100
    return [{"name": f"{name} 펀딩비", "value": f"{rate:.4f}%", "chg": f"연 {rate * 3 * 365:.1f}%", "cls": cls(rate), "note": "8시간마다 롱이 숏에게 주는 이자. 높을수록 롱 쏠림 (바이낸스 무기한)", "spark": None}]


def interest(sym, name):
    d = get(fapi + f"futures/data/openInterestHist?symbol={sym}&period=1d&limit=30").json()
    v = [float(x["sumOpenInterestValue"]) for x in d]
    return [{"name": f"{name} 미결제약정", "value": usd(v[-1]), "chg": sign((v[-1] / v[-2] - 1) * 100, 1, "%"), "cls": "flat", "note": "아직 청산되지 않은 선물 계약의 크기. 변화는 전일 대비 (바이낸스)", "spark": [round(x / 1e9, 3) for x in v]}]


def ratio(sym, name):
    d = get(fapi + f"futures/data/globalLongShortAccountRatio?symbol={sym}&period=1d&limit=30").json()
    v = [float(x["longShortRatio"]) for x in d]
    return [{"name": f"{name} 롱·숏 비율", "value": f"{v[-1]:.2f}", "chg": f"롱 {float(d[-1]['longAccount']) * 100:.0f}%", "cls": "flat", "note": "롱 계정 수 ÷ 숏 계정 수 (바이낸스 전체 계정)", "spark": [round(x, 3) for x in v]}]
