"""자원 종류별 목록."""
import time

from monitoring.datasets.wikidata import _point, sparql
from monitoring.records import table

RES_KINDS = [("Q211748", "유전"), ("Q12353044", "정유 시설"), ("Q15709854", "LNG 터미널")]


def build_resources():
    """전략 자원: 유전·정유 시설·LNG 터미널과, 여러 언어판 위키에 실릴 만큼 알려진 광산 (Wikidata)."""
    rows, seen = [], set()
    def take(found, kind):
        for b in found:
            at, name = _point(b.get("coord")), b.get("ko") or b.get("en")
            if at and name and b["x"] not in seen:
                seen.add(b["x"]); rows.append([at[0], at[1], name, kind, b.get("iso") or ""])
    base = "?x wdt:P625 ?coord . OPTIONAL { ?x wdt:P17 ?c . ?c wdt:P297 ?iso } OPTIONAL { ?x rdfs:label ?ko FILTER(lang(?ko) = 'ko') } OPTIONAL { ?x rdfs:label ?en FILTER(lang(?en) = 'en') }"
    for qid, kind in RES_KINDS:
        take(sparql("SELECT ?x ?ko ?en ?coord ?iso WHERE { ?x wdt:P31 wd:%s . %s }" % (qid, base)), kind)
        time.sleep(1.5)
    take(sparql("SELECT ?x ?ko ?en ?coord ?iso WHERE { ?x wdt:P31 wd:Q820477 ; wikibase:sitelinks ?n . FILTER(?n >= 3) %s }" % base), "광산")
    return table(["lon", "lat", "name", "kind", "iso"], rows)
