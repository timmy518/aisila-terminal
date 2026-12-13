"""종목별 평균 목표가 해석."""


def target_mean(models, ticker):
    stock = next((s for s in models.get("stocks") or [] if str(s.get("_id", "")).upper() == ticker), {})
    con = (stock.get("analystRatings") or {}).get("all") or {}
    mean = (con.get("priceTarget") or {}).get("value")
    if not con.get("total") or not mean: raise RuntimeError("TipRanks 합의치 없음")  # ETF나 애널리스트가 안 다루는 종목
    return con, mean
