"""애널리스트별 의견 이력."""
from datetime import datetime

from research.rating_labels import TR_SITE_ACTION
from research.rating_order import rating_order


def rating_history(models, ticker):
    experts = {e.get("_id"): e for e in models.get("experts") or []}
    rows = []
    ratings, shown = rating_order(models, ticker)
    for r in sorted(ratings, key=lambda r: shown.get(r.get("_id"), len(shown))):
        who = experts.get((r.get("expert") or {}).get("uid")) or {}
        if who.get("aiModel") or not who.get("firm"): continue  # AI 모델 이름으로 올라온 의견은 뺀다 (합의치에도 들어가지 않는다)
        try: ts = int(datetime.fromisoformat(r["date"].replace("Z", "+00:00")).timestamp())
        except (KeyError, ValueError, AttributeError): continue
        rank = (who.get("rank") or {}).get("rank")
        rows.append({"ts": ts, "firm": who["firm"], "name": who.get("name"), "stars": round(rank * 5, 1) if isinstance(rank, (int, float)) else None,
                     "action": TR_SITE_ACTION.get(r.get("action"), r.get("action")), "to": r.get("position"), "from": "",
                     "pt": (r.get("priceTarget") or {}).get("value") or None, "ptPrior": r.get("oldPriceTarget") or None})
    return rows
