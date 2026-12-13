"""공공기관 목록."""
import time

from monitoring.datasets.wikidata import _point, sparql
from monitoring.records import table

GOV_KINDS = [("Q245016", "군 기지"), ("Q695850", "공군 기지"), ("Q1324633", "해군 기지"), ("Q192350", "정부 부처"), ("Q481289", "관저"), ("Q66344", "중앙은행"),
             ("Q47913", "정보기관"), ("Q7138926", "의회"), ("Q194188", "우주 기지"), ("Q11691", "증권거래소"), ("Q3917681", "대사관")]


def build_gov():
    """정부·군 시설의 위치 (Wikidata). 종류를 늘리려면 GOV_KINDS에 (Wikidata 번호, 이름)을 더한다."""
    rows, seen = [], set()
    for qid, kind in GOV_KINDS:
        found = sparql("SELECT ?x ?ko ?en ?coord ?iso WHERE { ?x wdt:P31 wd:%s ; wdt:P625 ?coord . OPTIONAL { ?x wdt:P17 ?c . ?c wdt:P297 ?iso } "
                       "OPTIONAL { ?x rdfs:label ?ko FILTER(lang(?ko) = 'ko') } OPTIONAL { ?x rdfs:label ?en FILTER(lang(?en) = 'en') } }" % qid)
        for b in found:
            at, name = _point(b.get("coord")), b.get("ko") or b.get("en")
            if at and name and b["x"] not in seen:
                seen.add(b["x"]); rows.append([at[0], at[1], name, kind, b.get("iso") or "", b["x"].rsplit("/", 1)[1]])
        time.sleep(1.5)
    return table(["lon", "lat", "name", "kind", "iso", "qid"], rows)
