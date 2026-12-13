"""일본 쓰나미 해안 추정값."""
from coastal.japan.codes import ko
from coastal.japan.heights import _num, height_text
from coastal.japan.values import epoch, items, txt

def estimated(d, eid):
    """VTSE52 의 '먼바다 관측으로 어림한 해안 높이': Tsunami/Estimation/Item"""
    out = []
    for it in items((((d.get("Body") or {}).get("Tsunami") or {}).get("Estimation") or {}).get("Item")):
        fh, mh = it.get("FirstHeight") or {}, it.get("MaxHeight") or {}
        h = height_text(mh.get("TsunamiHeight") or mh.get("Condition"))
        out.append({"name": txt((it.get("Area") or {}).get("Name")), "arrival": epoch(fh.get("ArrivalTime")), "fcond": ko(txt(fh.get("Condition"))), "height": h, "h": _num(h), "eid": eid})
    return out
