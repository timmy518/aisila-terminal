"""애널리스트 의견 집계."""
from research.consensus import apply_consensus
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
        apply_consensus(nq, out, whole)
    except Exception as e:
        print(f"[market] 나스닥 목표가 합의치 조회 실패 ({sym}): {type(e).__name__}")
    return out
