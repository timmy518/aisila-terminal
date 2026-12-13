"""직위와 국가 연결."""
from monitoring.datasets.cabinet import append_terms
from monitoring.datasets.appointments import latest_appointments
from monitoring.datasets.terms import term_starts
from monitoring.datasets.leaders import leader_rows

from monitoring.datasets.storage import read_set
from monitoring.datasets.wikidata import sparql
from monitoring.records import table

MINISTERS = [("Q7330070", "외무장관", 0.7), ("Q2518691", "국방장관", 1.05), ("Q7614320", "재무장관", 1.4)]  # (Wikidata의 직책 종류, 이름, 수도에서 옆으로 비켜 놓을 경도)


def build_people():
    """나라별 국가원수·정부수반과 외무·국방·재무장관 (Wikidata). 자리는 그 나라의 수도. 사람의 실제 위치가 아니다.
    장관은 Wikidata에 끝난 임기가 남아 있는 일이 많아, 지금 정부수반의 취임일보다 먼저 시작한 임기는 싣지 않는다 (그래서 빠지는 나라가 있다)."""
    land = {r[0]: r for r in read_set("countries")["rows"]}
    rows = leader_rows(land, sparql)
    try:
        since = term_starts(sparql)
        for qid, role, shift in MINISTERS:
            best = latest_appointments(qid, sparql)
            append_terms(rows, land, best, since, role, shift)
    except Exception as e: print(f"[atlas] 장관 목록을 받지 못함: {type(e).__name__}: {e}")
    return table(["lon", "lat", "name", "role", "country", "iso", "en", "img", "qid"], rows)
