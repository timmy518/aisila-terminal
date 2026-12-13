"""애널리스트 의견 집계."""
from research.recommendations import recommendations
from markets.instruments import RE_KR_TICKER
from research.nasdaq import nasdaq_api, nasdaq_symbol
from research.tipranks_site import TR_SITE, load_tipranks_site
from research.yahoo import yahoo_summary

def load_stock_analyst(sym):
    try: d = yahoo_summary(sym, "financialData,recommendationTrend,upgradeDowngradeHistory")
    except RuntimeError: d = {}  # ETF·지수처럼 애널리스트 자료가 없는 종목
    out = recommendations(d)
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
