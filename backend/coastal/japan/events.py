"""일본 쓰나미 발표별 사건 정보."""
from coastal.japan.values import epoch, items, txt


def add_event(st, d, x, body, alive, eid, rdt, valid):
    eq = items(body.get("Earthquake"))[0] if items(body.get("Earthquake")) else {}
    hyp = (eq.get("Hypocenter") or {}).get("Area") or {}
    st["events"].append({"eid": eid, "rdt": rdt, "title": (d.get("Head") or {}).get("Title") or x.get("ttl") or "", "headline": txt(((d.get("Head") or {}).get("Headline") or {}).get("Text")),
                         "anm": hyp.get("Name") or x.get("anm") or "", "en": hyp.get("enName") or x.get("en_anm") or "", "mag": txt(eq.get("Magnitude")) or x.get("mag") or "",
                         "origin": epoch(eq.get("OriginTime")), "valid": valid, "top": max(a["lvl"] for a in alive)})
