"""디지털 자산 요약."""
from datetime import datetime, timezone

from regional.cards import thin
from regional.crypto.symbols import GECKO
from regional.formats import sign, usd
from regional.http import get
from regional.memo import memo

def crypto_cards(ctx):
    items = []
    def add(fn):
        try: items.extend(x for x in fn() if x)
        except Exception as e: print(f"[regions] 크립토 요약 실패: {type(e).__name__}: {str(e)[:80]}")
    def market():
        d = memo("gecko_global", 300, lambda: get(GECKO + "global").json()["data"])
        day = d.get("market_cap_change_percentage_24h_usd") or 0
        return [{"name": "전체 시가총액", "value": usd(d["total_market_cap"]["usd"]), "note": f"24시간 {sign(day, 2, '%')}", "dir": (day > 0) - (day < 0), "tip": "코인게코", "spark": None},
                {"name": "비트코인 점유율", "value": f"{d['market_cap_percentage']['btc']:.1f}%", "note": f"이더리움 {d['market_cap_percentage']['eth']:.1f}%", "dir": 0, "tip": "전체 시가총액에서 비트코인이 차지하는 몫", "spark": None},
                {"name": "24시간 거래대금", "value": usd(d["total_volume"]["usd"]), "note": "현물 전체", "dir": 0, "tip": "코인게코", "spark": None}]
    add(market)
    def flow(name, key, url, pick, tip):
        pts = memo(key, 3600, lambda: [(datetime.fromtimestamp(int(x["date"]), timezone.utc).strftime("%Y%m%d"), pick(x)) for x in get(url, timeout=20).json()][-400:])
        month = (pts[-1][1] / pts[-31][1] - 1) * 100 if len(pts) > 30 else 0
        return [{"name": name, "value": usd(pts[-1][1]), "note": f"30일 {sign(month, 1, '%')}", "dir": (month > 0) - (month < 0), "tip": tip, "spark": [round(v / 1e9, 2) for _, v in thin(pts[-180:], 3)]}]
    add(lambda: flow("스테이블코인 총량", "llama_stables", "https://stablecoins.llama.fi/stablecoincharts/all", lambda x: float(x["totalCirculatingUSD"]["peggedUSD"]), "달러에 연동된 스테이블코인의 유통량. 늘면 크립토 시장으로 들어오는 자금이 는다는 신호 (디파이라마)"))
    add(lambda: flow("디파이 예치 자산", "llama_tvl", "https://api.llama.fi/v2/historicalChainTvl", lambda x: float(x["tvl"]), "디파이에 예치된 자산(TVL) (디파이라마)"))
    if not items: raise RuntimeError("요약 자료를 받지 못함")
    return {"kind": "cards", "sub": "코인게코 · 디파이라마", "items": items}
