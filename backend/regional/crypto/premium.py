"""국내외 거래소 가격 차 계산."""
from regional.formats import cls, sign
from regional.http import get


def premium(ctx):
    up = {x["market"]: float(x["trade_price"]) for x in get("https://api.upbit.com/v1/ticker?markets=KRW-BTC,KRW-USDT").json()}
    krw = [c for _, c in ctx["px"].get("KRW=X", [])]
    coinbase = float(get("https://api.exchange.coinbase.com/products/BTC-USD/ticker").json()["price"])
    try: world = float(get("https://api.binance.com/api/v3/ticker/price?symbol=BTCUSDT").json()["price"])
    except Exception: world = None
    out = []
    if krw:
        ref = world or coinbase
        kimchi = (up["KRW-BTC"] / (ref * krw[-1]) - 1) * 100
        out.append({"name": "김치 프리미엄 (비트코인)", "value": sign(kimchi, 2, "%"), "chg": "", "cls": cls(kimchi), "note": f"업비트 원화 가격이 해외 가격을 환율({krw[-1]:,.0f}원)로 바꾼 것보다 얼마나 비싼가", "spark": None})
        tether = (up["KRW-USDT"] / krw[-1] - 1) * 100
        out.append({"name": "테더 원화 프리미엄", "value": sign(tether, 2, "%"), "chg": f"{up['KRW-USDT']:,.0f}원", "cls": cls(tether), "note": "업비트의 테더(USDT) 원화 가격이 환율보다 얼마나 비싼가", "spark": None})
    if world:
        cb = (coinbase / world - 1) * 100
        out.append({"name": "코인베이스 프리미엄", "value": sign(cb, 3, "%"), "chg": "", "cls": cls(cb), "note": "코인베이스 달러 가격이 바이낸스 테더 가격보다 얼마나 비싼가. 플러스면 미국 쪽 매수가 강하다는 신호", "spark": None})
    return out
