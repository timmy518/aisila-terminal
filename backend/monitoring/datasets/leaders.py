"""국가별 대표 직위와 중복 제거."""
import time


def leader_rows(land, sparql):
    rows, seen = [], set()
    for prop, role in (("P35", "국가원수"), ("P6", "정부수반")):
        found = sparql("SELECT ?iso ?p ?ko ?en ?img WHERE { ?c wdt:P31 wd:Q3624078 ; wdt:P297 ?iso ; wdt:%s ?p . OPTIONAL { ?p rdfs:label ?ko FILTER(lang(?ko) = 'ko') } "
                       "OPTIONAL { ?p rdfs:label ?en FILTER(lang(?en) = 'en') } OPTIONAL { ?p wdt:P18 ?img } }" % prop)
        for b in found:
            c, key = land.get(b.get("iso")), (b.get("iso"), role, b["p"])
            if not c or key in seen or not (b.get("ko") or b.get("en")): continue
            seen.add(key)
            rows.append([round(c[4] + (0.0 if role == "국가원수" else 0.35), 3), c[5], b.get("ko") or b["en"], role, c[2], c[0], b.get("en") or "", b.get("img") or "", b["p"].rsplit("/", 1)[1]])
        time.sleep(1.5)
    return rows
