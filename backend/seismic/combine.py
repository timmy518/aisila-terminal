"""일본 기상청 지진 발표별 결합."""
from seismic.hypocenter import where


def merge_bulletins(lst):
    by = {}
    for x in sorted(lst if isinstance(lst, list) else [], key=lambda x: str(x.get("rdt") or "")):
        if not x.get("eid") or x.get("ift") == "取消": continue
        qd = by.setdefault(x["eid"], {})
        at = where(x.get("cod"))
        if at: qd.update(lat=at[0], lon=at[1], depth=at[2], anm=x.get("anm") or "", en=x.get("en_anm") or "", mag=x.get("mag") or "")
        if x.get("maxi"): qd["maxi"] = x["maxi"]
        if isinstance(x.get("int"), list) and x["int"]: qd["int"] = x["int"]
        qd.setdefault("at", x.get("at")); qd["ttl"] = x.get("ttl") or ""
    return by
