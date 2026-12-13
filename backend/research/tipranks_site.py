"""TipRanks 웹 조회 경계."""
import threading
import time
from datetime import datetime

from markets.http import SESSION
from research.nasdaq import nasdaq_symbol

# ---- TipRanks 종목 화면의 자료 파일 (열쇠 없이). 목표가 합의치와 애널리스트별 최근 의견의 1순위 경로
# 사용자 결정으로 쓴다 (2026-10-05): TipRanks 사이트 약관은 자동 수집을 금지하지만, 개인용·비공개로만 쓴다는 전제로 사용자가 지시했다.
# 그래서 로그인이나 차단을 돌아가는 짓은 하지 않고, 종목당 3시간에 한 번만, 요청 사이에 간격을 두고 받는다. 거부되면 30분 쉬고 나스닥·Yahoo로 넘어간다
TR_SITE = {"lock": threading.Lock(), "last": 0.0, "skip": 0.0, "error": None, "ok": 0.0}
TR_SITE_GAP = 2.0
TR_SITE_ACTION = {"reiterated": "reit", "maintained": "main", "upgraded": "up", "downgraded": "down", "initiated": "init", "assigned": "init", "resumed": "init"}  # 화면의 RS_ACTION 표기로
TR_SITE_RATING = {"strongBuy": "strong_buy", "moderateBuy": "buy", "hold": "hold", "moderateSell": "underperform", "strongSell": "sell"}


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
    # stock = next((s for s in models.get("stocks") or [] if str(s.get("_id", "")).upper() == ticker), {})
    # con = (stock.get("analystRatings") or {}).get("all") or {}
    # mean = (con.get("priceTarget") or {}).get("value")
    # if not con.get("total") or not mean: raise RuntimeError("TipRanks 합의치 없음")  # ETF나 애널리스트가 안 다루는 종목
    # experts = {e.get("_id"): e for e in models.get("experts") or []}
    # rows = []
    # # TipRanks 화면에 나오는 순서 그대로 (최신순이고, 같은 날짜 안의 순서도 그쪽이 정해 준 대로). 그 순서표에 없는 것은 날짜순으로 뒤에 붙인다
    # extra = next((s for s in models.get("stocks_extra") or [] if str(s.get("_id", "")).upper() == ticker), {})
    # shown = {key: n for n, key in enumerate((extra.get("analysts") or {}).get("ratings") or [])}
    # ratings = sorted(models.get("ratings") or [], key=lambda r: r.get("date") or "", reverse=True)
    # for r in sorted(ratings, key=lambda r: shown.get(r.get("_id"), len(shown))):
    #     who = experts.get((r.get("expert") or {}).get("uid")) or {}
    #     if who.get("aiModel") or not who.get("firm"): continue  # AI 모델 이름으로 올라온 의견은 뺀다 (합의치에도 들어가지 않는다)
    #     try: ts = int(datetime.fromisoformat(r["date"].replace("Z", "+00:00")).timestamp())
    #     except (KeyError, ValueError, AttributeError): continue
    #     rank = (who.get("rank") or {}).get("rank")
    #     rows.append({"ts": ts, "firm": who["firm"], "name": who.get("name"), "stars": round(rank * 5, 1) if isinstance(rank, (int, float)) else None,
    #                  "action": TR_SITE_ACTION.get(r.get("action"), r.get("action")), "to": r.get("position"), "from": "",
    #                  "pt": (r.get("priceTarget") or {}).get("value") or None, "ptPrior": r.get("oldPriceTarget") or None})
    # buy, hold, sell = (int(con.get(k) or 0) for k in ("buy", "hold", "sell"))
    # TR_SITE["ok"], TR_SITE["error"] = time.time(), None
    # return {"count": int(con["total"]), "mean": round(mean, 2), "median": None, "low": con.get("lowPriceTarget"), "high": con.get("highPriceTarget"), "buy": buy, "hold": hold, "sell": sell,
    #         "rating": TR_SITE_RATING.get(con.get("id")), "score": round((buy + hold * 3 + sell * 5) / max(1, buy + hold + sell), 2), "recent": rows, "basis": "3m", "source": "tipranks"}
    raise LookupError("게시용은 TipRanks 공식 API만 사용합니다")
