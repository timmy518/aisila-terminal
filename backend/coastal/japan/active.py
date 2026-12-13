"""일본 쓰나미 예보구역 확인."""
from coastal.japan.codes import KIND, ko
from coastal.japan.heights import height_text
from coastal.japan.values import epoch, items, txt


def active_areas(body, eid):
    alive = []
    for it in items(((body.get("Tsunami") or {}).get("Forecast") or {}).get("Item")):
        code = str(((it.get("Area") or {}).get("Code")) or ""); kc = str((((it.get("Category") or {}).get("Kind")) or {}).get("Code") or "")
        if kc not in KIND: continue
        fh, mh = it.get("FirstHeight") or {}, it.get("MaxHeight") or {}
        alive.append({"code": code, "name": (it.get("Area") or {}).get("Name") or "", "en": (it.get("Area") or {}).get("enName") or "", "kcode": kc, "kind": KIND[kc][0],
                      "lvl": KIND[kc][1], "color": KIND[kc][2], "height": height_text(mh.get("TsunamiHeight") or mh.get("Condition")),
                      "arrival": epoch(fh.get("ArrivalTime")), "cond": ko(txt(fh.get("Condition"))), "eid": eid})
    return alive
