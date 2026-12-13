"""일본 쓰나미 관측 지점 자료."""
from coastal.japan.codes import INIT_KO, ko
from coastal.japan.heights import _num, height_text
from coastal.japan.values import epoch, items, txt

def observed(d, eid):
    """VTSE51·VTSE52 의 관측점: Tsunami/Observation/Item/Station"""
    out = []
    for it in items((((d.get("Body") or {}).get("Tsunami") or {}).get("Observation") or {}).get("Item")):
        area = txt((it.get("Area") or {}).get("Name"))
        for s in items(it.get("Station")):
            fh, mh = s.get("FirstHeight") or {}, s.get("MaxHeight") or {}
            h = height_text(mh.get("TsunamiHeight"))
            out.append({"name": txt(s.get("Name")), "en": txt(s.get("enName")), "code": txt(s.get("Code")), "area": area, "sensor": txt(s.get("Sensor")),
                        "first": epoch(fh.get("ArrivalTime")), "init": INIT_KO.get(txt(fh.get("Initial")), txt(fh.get("Initial"))), "fcond": ko(txt(fh.get("Condition"))),
                        "max_at": epoch(mh.get("DateTime")), "height": h, "h": _num(h), "cond": ko(txt(mh.get("Condition"))), "eid": eid})
    return out
