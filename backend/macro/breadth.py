"""시장 상승·하락 종목 비율."""


def market_breadth(stocks):
    breadth = None
    if stocks:
        d1 = [s["d1"] for s in stocks if s["d1"] is not None]
        d20 = [s["d20"] for s in stocks if s["d20"] is not None]
        breadth = {"adv": sum(v > 0 for v in d1), "dec": sum(v < 0 for v in d1), "total": len(d1),
                   "above20": round(sum(v > 0 for v in d20) / max(len(d20), 1) * 100, 1)}
    return breadth
