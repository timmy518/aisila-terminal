"""디지털 자산 요약."""
from regional.crypto.flows import flow
from regional.crypto.market_cap import market


def crypto_cards(ctx):
    items = []
    def add(fn):
        try: items.extend(x for x in fn() if x)
        except Exception as e: print(f"[regions] 크립토 요약 실패: {type(e).__name__}: {str(e)[:80]}")
    add(market)
    add(lambda: flow("스테이블코인 총량", "llama_stables", "https://stablecoins.llama.fi/stablecoincharts/all", lambda x: float(x["totalCirculatingUSD"]["peggedUSD"]), "달러에 연동된 스테이블코인의 유통량. 늘면 크립토 시장으로 들어오는 자금이 는다는 신호 (디파이라마)"))
    add(lambda: flow("디파이 예치 자산", "llama_tvl", "https://api.llama.fi/v2/historicalChainTvl", lambda x: float(x["tvl"]), "디파이에 예치된 자산(TVL) (디파이라마)"))
    if not items: raise RuntimeError("요약 자료를 받지 못함")
    return {"kind": "cards", "sub": "코인게코 · 디파이라마", "items": items}
