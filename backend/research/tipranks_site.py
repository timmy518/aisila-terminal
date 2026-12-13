"""TipRanks 웹 조회 경계."""
from research.rating_history import rating_history
from research.target_mean import target_mean
import threading
import time

from markets.http import SESSION
from research.nasdaq import nasdaq_symbol
from research.rating_labels import TR_SITE_RATING

# ---- TipRanks 종목 화면의 자료 파일 (열쇠 없이). 목표가 합의치와 애널리스트별 최근 의견의 1순위 경로
# 사용자 결정으로 쓴다 (2026-10-05): TipRanks 사이트 약관은 자동 수집을 금지하지만, 개인용·비공개로만 쓴다는 전제로 사용자가 지시했다.
# 그래서 로그인이나 차단을 돌아가는 짓은 하지 않고, 종목당 3시간에 한 번만, 요청 사이에 간격을 두고 받는다. 거부되면 30분 쉬고 나스닥·Yahoo로 넘어간다
TR_SITE = {"lock": threading.Lock(), "last": 0.0, "skip": 0.0, "error": None, "ok": 0.0}
TR_SITE_GAP = 2.0
def load_tipranks_site(sym):
    # 게시용에서 웹 자동 수집 중지
    # ticker = nasdaq_symbol(sym)
    # if TR_SITE["skip"] > time.time(): raise RuntimeError("TipRanks 접속을 잠시 쉬는 중")
    # with TR_SITE["lock"]:
    #     gap = TR_SITE["last"] + TR_SITE_GAP - time.time()
    #     if gap > 0: time.sleep(gap)
    #     try: res = SESSION.get(f"https://www.tipranks.com/stocks/{ticker.lower()}/stock-forecast/payload.json", timeout=15)
    #     finally: TR_SITE["last"] = time.time()
    # if res.status_code in (403, 429): TR_SITE["skip"] = time.time() + 1800
    # if res.status_code in (400, 404): raise LookupError("TipRanks에 없는 종목")  # ETF 등. 오류로 치지 않는다
    # res.raise_for_status()
    # models = res.json().get("models") or {}
    # con, mean = target_mean(models, ticker)
    # rows = rating_history(models, ticker)
    # buy, hold, sell = (int(con.get(k) or 0) for k in ("buy", "hold", "sell"))
    # TR_SITE["ok"], TR_SITE["error"] = time.time(), None
    # return {"count": int(con["total"]), "mean": round(mean, 2), "median": None, "low": con.get("lowPriceTarget"), "high": con.get("highPriceTarget"), "buy": buy, "hold": hold, "sell": sell,
    #         "rating": TR_SITE_RATING.get(con.get("id")), "score": round((buy + hold * 3 + sell * 5) / max(1, buy + hold + sell), 2), "recent": rows, "basis": "3m", "source": "tipranks"}
    raise LookupError("게시용은 TipRanks 공식 API만 사용합니다")
