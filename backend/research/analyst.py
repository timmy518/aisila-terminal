"""애널리스트 의견 집계."""
from markets.instruments import RE_KR_TICKER
from research.nasdaq import nasdaq_api, nasdaq_symbol
from research.tipranks_site import TR_SITE, load_tipranks_site
from research.values import _raw
from research.yahoo import yahoo_summary

def load_stock_analyst(sym):
    try: d = yahoo_summary(sym, "financialData,recommendationTrend,upgradeDowngradeHistory")
    except RuntimeError: d = {}  # ETF·지수처럼 애널리스트 자료가 없는 종목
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
    if RE_KR_TICKER.fullmatch(sym): return out
    whole = {"count": out["count"], "mean": out["mean"]} if out["count"] and out["mean"] else None
    # 게시용에서 웹 자동 수집 중지
    # # 1순위: TipRanks 종목 화면의 자료 (최근 3개월 합의치 + 애널리스트별 최근 의견)
    # try:
    #     out.update(load_tipranks_site(sym), all=whole)
    #     return out
    # except LookupError: pass
    # except Exception as e:
    #     TR_SITE["error"] = f"{type(e).__name__}: {e}"[:160]
    # 2순위: 합의치만 나스닥의 것으로 (같은 3개월 기준 수치). 증권사별 목록은 Yahoo 것 그대로. 이것도 없으면 위의 Yahoo 값 그대로
    try:
        nq = nasdaq_api(f"analyst/{nasdaq_symbol(sym)}/targetprice") or {}
        c = nq.get("consensusOverview") or {}
        buy, hold, sell = (int(c.get(k) or 0) for k in ("buy", "hold", "sell"))
        if c.get("priceTarget") and buy + hold + sell:
            score = (buy + hold * 3 + sell * 5) / (buy + hold + sell)  # 1(매수)~5(매도)
            out.update(all=whole, source="nasdaq", count=buy + hold + sell, mean=c["priceTarget"], median=None, low=c.get("lowPriceTarget"), high=c.get("highPriceTarget"), buy=buy, hold=hold, sell=sell,
                       score=round(score, 2), rating="strong_buy" if score <= 1.5 else "buy" if score <= 2.5 else "hold" if score <= 3.5 else "underperform" if score <= 4.5 else "sell", basis="3m",
                       trend=[{"ts": h.get("x"), "mean": h.get("y"), "buy": (h.get("z") or {}).get("buy"), "hold": (h.get("z") or {}).get("hold"), "sell": (h.get("z") or {}).get("sell")}
                              for h in nq.get("historicalConsensus") or [] if h.get("y")])
    except Exception as e:
        print(f"[market] 나스닥 목표가 합의치 조회 실패 ({sym}): {type(e).__name__}")
    return out
