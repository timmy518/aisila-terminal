"""디지털 자산 종합 심리 표시."""
from macro.sentiment import FEARGREED
from regional.crypto.sentiment import crypto_sentiment
from regional.memo import memo

def crypto_gauge(ctx):
    fg = (FEARGREED.get() or {}).get("crypto")
    if not fg: raise RuntimeError("공포·탐욕 지수를 받지 못함")
    try: parts = memo("crypto_sentiment", 1800, crypto_sentiment)
    except Exception as e:
        parts = []
        print(f"[regions] 크립토 심리 세부 항목 실패: {type(e).__name__}: {str(e)[:80]}")
    foot = ""
    if parts:
        foot = ("세부 항목은 이 지수를 내는 곳이 공개하지 않습니다. 위 항목들은 터미널이 그 지수와 같은 재료(가격·거래량·변동성·비트코인 쏠림)에 선물·옵션·자금 지표를 더해, 지금 값이 지난 1년 가운데 어디쯤인지를 0~100으로 매긴 추정치입니다"
                + f" (평균 {round(sum(p['score'] for p in parts) / len(parts))}). 소셜 반응과 검색량은 무료 자료가 없어 빠졌고, 계산 방식이 달라 공식 지수와 값이 어긋날 수 있습니다.")
    return {"kind": "gauge", "sub": "0에 가까울수록 공포 · 100에 가까울수록 탐욕", "groups": [{"name": "크립토", "source": "alternative.me (종합 점수)", **fg, "parts": parts, "foot": foot,
            "why": "세부 항목은 공개되지 않습니다 (변동성·거래량·소셜 반응·비트코인 점유율·검색량을 합쳐 만든 지수)"}]}
