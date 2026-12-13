"""네트워크 연산량 표시."""
from regional.cards import thin
from regional.formats import sign
from regional.http import get
from regional.memo import memo


def hashrate():
    v = memo("btc_hash", 3 * 3600, lambda: [x["y"] for x in get("https://api.blockchain.info/charts/hash-rate?timespan=180days&format=json&sampled=true", timeout=20).json()["values"]])
    return [{"name": "비트코인 해시레이트", "value": f"{v[-1] / 1e6:,.0f} EH/s", "chg": sign((v[-1] / v[-31] - 1) * 100, 1, "%") if len(v) > 30 else "", "cls": "flat", "note": "채굴에 투입된 연산력. 변화는 30일 전 대비 (블록체인닷컴)", "spark": [round(x / 1e6, 1) for x in thin(v, 3)]}]
