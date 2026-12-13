"""거래소 간 가격 차와 네트워크 표시."""
from regional.cards import thin
from regional.formats import cls, sign
from regional.http import get
from regional.memo import memo

def crypto_premium(ctx):
    """국내·미국 거래소 가격이 해외와 얼마나 다른가, 그리고 비트코인 네트워크"""
    rows = []
    def add(fn):
        try: rows.extend(x for x in fn() if x)
        except Exception as e: print(f"[regions] 크립토 프리미엄 실패: {type(e).__name__}: {str(e)[:80]}")
    def premium():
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
    add(premium)
    def hashrate():
        v = memo("btc_hash", 3 * 3600, lambda: [x["y"] for x in get("https://api.blockchain.info/charts/hash-rate?timespan=180days&format=json&sampled=true", timeout=20).json()["values"]])
        return [{"name": "비트코인 해시레이트", "value": f"{v[-1] / 1e6:,.0f} EH/s", "chg": sign((v[-1] / v[-31] - 1) * 100, 1, "%") if len(v) > 30 else "", "cls": "flat", "note": "채굴에 투입된 연산력. 변화는 30일 전 대비 (블록체인닷컴)", "spark": [round(x / 1e6, 1) for x in thin(v, 3)]}]
    add(hashrate)
    def fees():
        f = get("https://mempool.space/api/v1/fees/recommended").json()
        return [{"name": "비트코인 전송 수수료", "value": f"{f['fastestFee']} sat/vB", "chg": f"느리게 {f['hourFee']}", "cls": "flat", "note": "다음 블록에 들어가려면 필요한 수수료. 높을수록 네트워크가 붐빈다 (mempool.space)", "spark": None}]
    add(fees)
    if not rows: raise RuntimeError("자료를 받지 못함")
    return {"kind": "rows", "sub": "업비트 · 코인베이스 · 바이낸스 · 블록체인닷컴", "rows": rows}
