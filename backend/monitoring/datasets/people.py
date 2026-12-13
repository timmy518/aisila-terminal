"""직위와 국가 연결."""
import time

from monitoring.datasets.storage import read_set
from monitoring.datasets.wikidata import sparql
from monitoring.records import table

MINISTERS = [("Q7330070", "외무장관", 0.7), ("Q2518691", "국방장관", 1.05), ("Q7614320", "재무장관", 1.4)]  # (Wikidata의 직책 종류, 이름, 수도에서 옆으로 비켜 놓을 경도)


def build_people():
    """나라별 국가원수·정부수반과 외무·국방·재무장관 (Wikidata). 자리는 그 나라의 수도. 사람의 실제 위치가 아니다.
    장관은 Wikidata에 끝난 임기가 남아 있는 일이 많아, 지금 정부수반의 취임일보다 먼저 시작한 임기는 싣지 않는다 (그래서 빠지는 나라가 있다)."""
    land = {r[0]: r for r in read_set("countries")["rows"]}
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
    try:
        since = {}  # 나라 -> 지금 정부수반(없으면 국가원수)의 취임일
        for prop in ("P35", "P6"):  # 국가원수의 취임일을 먼저 적고, 정부수반이 있으면 그것으로 덮는다
            latest = {}
            for b in sparql("SELECT ?iso ?start WHERE { ?c wdt:P31 wd:Q3624078 ; wdt:P297 ?iso ; p:%s ?st . ?st pq:P580 ?start . FILTER NOT EXISTS { ?st pq:P582 ?e } }" % prop):
                latest[b["iso"]] = max(latest.get(b["iso"], ""), b["start"])
            since.update(latest)
            time.sleep(1.5)
        for qid, role, shift in MINISTERS:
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
            for iso, b in best.items():
                c = land.get(iso)
                if not c or not (b.get("ko") or b.get("en")) or b["start"][:10] < (since.get(iso) or "9999")[:10]: continue
                rows.append([round(c[4] + shift, 3), c[5], b.get("ko") or b["en"], role, c[2], iso, b.get("en") or "", b.get("img") or "", b["p"].rsplit("/", 1)[1]])
    except Exception as e: print(f"[atlas] 장관 목록을 받지 못함: {type(e).__name__}: {e}")
    return table(["lon", "lat", "name", "role", "country", "iso", "en", "img", "qid"], rows)
