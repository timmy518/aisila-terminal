"""야후 애널리스트 의견 집계."""
from research.values import _raw


def recommendations(d):
    fin = d.get("financialData") or {}
    trend = ((d.get("recommendationTrend") or {}).get("trend") or [{}])[0]
    history = ((d.get("upgradeDowngradeHistory") or {}).get("history") or [])[:80]  # 화면은 증권사마다 최근 것 하나씩만 쓴다
    out = {
        "count": _raw(fin, "numberOfAnalystOpinions") or 0, "mean": _raw(fin, "targetMeanPrice"), "median": _raw(fin, "targetMedianPrice"),
        "low": _raw(fin, "targetLowPrice"), "high": _raw(fin, "targetHighPrice"), "rating": fin.get("recommendationKey"), "score": _raw(fin, "recommendationMean"),
        "buy": (trend.get("strongBuy") or 0) + (trend.get("buy") or 0), "hold": trend.get("hold") or 0, "sell": (trend.get("sell") or 0) + (trend.get("strongSell") or 0),
        "recent": [{"ts": h.get("epochGradeDate"), "firm": h.get("firm"), "action": h.get("action"), "to": h.get("toGrade"), "from": h.get("fromGrade"),
                    "pt": h.get("currentPriceTarget") or None, "ptPrior": h.get("priorPriceTarget") or None} for h in history],
        "basis": "all", "source": "yahoo",  # 위 합의치는 Yahoo의 것: 오래된 의견까지 포함한 전체 애널리스트 기준
    }
    return out
