"""직위별 최신 임명 자료 선택."""
import time


def latest_appointments(qid, sparql):
    best = {}
    for rel, where in (("P279", "P1001"), ("P31", "P1001"), ("P31", "P17")):
        try:
            found = sparql("SELECT ?iso ?p ?ko ?en ?img ?start WHERE { ?pos wdt:%s wd:%s ; wdt:%s ?c . ?c wdt:P31 wd:Q3624078 ; wdt:P297 ?iso . ?p p:P39 ?st . ?st ps:P39 ?pos ; pq:P580 ?start . "
                           "FILTER NOT EXISTS { ?st pq:P582 ?e } FILTER NOT EXISTS { ?p wdt:P570 ?d } FILTER(?start > '2016-01-01T00:00:00Z'^^xsd:dateTime) "
                           "OPTIONAL { ?p rdfs:label ?ko FILTER(lang(?ko) = 'ko') } OPTIONAL { ?p rdfs:label ?en FILTER(lang(?en) = 'en') } OPTIONAL { ?p wdt:P18 ?img } }" % (rel, qid, where))
        except Exception: found = []
        for b in found:
            if b["iso"] not in best or b["start"] > best[b["iso"]]["start"]: best[b["iso"]] = b
        time.sleep(1.5)
    return best
