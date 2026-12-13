"""거래소 간 가격 차와 네트워크 표시."""
from regional.crypto.premium import premium
from regional.cards import thin
from regional.formats import sign
from regional.http import get
from regional.memo import memo

def crypto_premium(ctx):
    """국내·미국 거래소 가격이 해외와 얼마나 다른가, 그리고 비트코인 네트워크"""
    rows = []
    def add(fn):
        try: rows.extend(x for x in fn() if x)
        except Exception as e: print(f"[regions] 크립토 프리미엄 실패: {type(e).__name__}: {str(e)[:80]}")
    add(lambda: premium(ctx))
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
