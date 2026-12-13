"""선물·옵션 지표 조립."""
import time

from regional.formats import cls, sign, usd
from regional.http import get
from regional.memo import memo

def crypto_deriv(ctx):
    """선물·옵션 시장: 펀딩비, 미결제약정, 롱·숏 비율(바이낸스), 내재변동성(데리비트)"""
    rows = []
    def add(fn):
        try: rows.extend(x for x in fn() if x)
        except Exception as e: print(f"[regions] 크립토 파생 실패: {type(e).__name__}: {str(e)[:80]}")
    fapi = "https://fapi.binance.com/"
    for sym, name in (("BTCUSDT", "비트코인"), ("ETHUSDT", "이더리움")):
        def funding(sym=sym, name=name):
            rate = float(get(fapi + f"fapi/v1/premiumIndex?symbol={sym}").json()["lastFundingRate"]) * 100
            return [{"name": f"{name} 펀딩비", "value": f"{rate:.4f}%", "chg": f"연 {rate * 3 * 365:.1f}%", "cls": cls(rate), "note": "8시간마다 롱이 숏에게 주는 이자. 높을수록 롱 쏠림 (바이낸스 무기한)", "spark": None}]
        def interest(sym=sym, name=name):
            d = get(fapi + f"futures/data/openInterestHist?symbol={sym}&period=1d&limit=30").json()
            v = [float(x["sumOpenInterestValue"]) for x in d]
            return [{"name": f"{name} 미결제약정", "value": usd(v[-1]), "chg": sign((v[-1] / v[-2] - 1) * 100, 1, "%"), "cls": "flat", "note": "아직 청산되지 않은 선물 계약의 크기. 변화는 전일 대비 (바이낸스)", "spark": [round(x / 1e9, 3) for x in v]}]
        def ratio(sym=sym, name=name):
            d = get(fapi + f"futures/data/globalLongShortAccountRatio?symbol={sym}&period=1d&limit=30").json()
            v = [float(x["longShortRatio"]) for x in d]
            return [{"name": f"{name} 롱·숏 비율", "value": f"{v[-1]:.2f}", "chg": f"롱 {float(d[-1]['longAccount']) * 100:.0f}%", "cls": "flat", "note": "롱 계정 수 ÷ 숏 계정 수 (바이낸스 전체 계정)", "spark": [round(x, 3) for x in v]}]
        add(funding); add(interest); add(ratio)
    now = int(time.time() * 1000)
    for cur, name in (("BTC", "비트코인"), ("ETH", "이더리움")):
        def dvol(cur=cur, name=name):
            d = memo("dvol_" + cur, 600, lambda: get(f"https://www.deribit.com/api/v2/public/get_volatility_index_data?currency={cur}&start_timestamp={now - 120 * 86400000}&end_timestamp={now}&resolution=1D").json()["result"]["data"])
            v = [x[4] for x in d]
            return [{"name": f"{name} 내재변동성 (DVOL)", "value": f"{v[-1]:.1f}", "chg": sign(v[-1] - v[-2], 1), "cls": "flat", "note": "옵션 가격에 담긴 앞으로 30일의 예상 변동성, 연율 % (데리비트). 주식의 VIX에 해당", "spark": [round(x, 2) for x in v]}]
        add(dvol)
    if not rows: raise RuntimeError("파생 자료를 받지 못함")
    return {"kind": "rows", "sub": "바이낸스 선물 · 데리비트", "rows": rows}
