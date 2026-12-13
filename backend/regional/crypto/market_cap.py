"""코인게코 시장 총계."""
from regional.crypto.symbols import GECKO
from regional.formats import sign, usd
from regional.http import get
from regional.memo import memo


def market():
    d = memo("gecko_global", 300, lambda: get(GECKO + "global").json()["data"])
    day = d.get("market_cap_change_percentage_24h_usd") or 0
    return [{"name": "전체 시가총액", "value": usd(d["total_market_cap"]["usd"]), "note": f"24시간 {sign(day, 2, '%')}", "dir": (day > 0) - (day < 0), "tip": "코인게코", "spark": None},
            {"name": "비트코인 점유율", "value": f"{d['market_cap_percentage']['btc']:.1f}%", "note": f"이더리움 {d['market_cap_percentage']['eth']:.1f}%", "dir": 0, "tip": "전체 시가총액에서 비트코인이 차지하는 몫", "spark": None},
            {"name": "24시간 거래대금", "value": usd(d["total_volume"]["usd"]), "note": "현물 전체", "dir": 0, "tip": "코인게코", "spark": None}]
