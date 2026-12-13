"""거래소 간 가격 차와 네트워크 표시."""
from regional.crypto.hashrate import hashrate
from regional.crypto.premium import premium
from regional.http import get

def crypto_premium(ctx):
    """국내·미국 거래소 가격이 해외와 얼마나 다른가, 그리고 비트코인 네트워크"""
    rows = []
    def add(fn):
        try: rows.extend(x for x in fn() if x)
        except Exception as e: print(f"[regions] 크립토 프리미엄 실패: {type(e).__name__}: {str(e)[:80]}")
    add(lambda: premium(ctx))
    add(hashrate)
    def fees():
        f = get("https://mempool.space/api/v1/fees/recommended").json()
        return [{"name": "비트코인 전송 수수료", "value": f"{f['fastestFee']} sat/vB", "chg": f"느리게 {f['hourFee']}", "cls": "flat", "note": "다음 블록에 들어가려면 필요한 수수료. 높을수록 네트워크가 붐빈다 (mempool.space)", "spark": None}]
    add(fees)
    if not rows: raise RuntimeError("자료를 받지 못함")
    return {"kind": "rows", "sub": "업비트 · 코인베이스 · 바이낸스 · 블록체인닷컴", "rows": rows}
