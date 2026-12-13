"""네트워크 전송 수수료."""
from regional.http import get


def fees():
    f = get("https://mempool.space/api/v1/fees/recommended").json()
    return [{"name": "비트코인 전송 수수료", "value": f"{f['fastestFee']} sat/vB", "chg": f"느리게 {f['hourFee']}", "cls": "flat", "note": "다음 블록에 들어가려면 필요한 수수료. 높을수록 네트워크가 붐빈다 (mempool.space)", "spark": None}]
