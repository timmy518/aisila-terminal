"""정부 구성 기준 취임일."""
import time


def term_starts(sparql):
    since = {}  # 나라 -> 지금 정부수반(없으면 국가원수)의 취임일
    for prop in ("P35", "P6"):  # 국가원수의 취임일을 먼저 적고, 정부수반이 있으면 그것으로 덮는다
        latest = {}
        for b in sparql("SELECT ?iso ?start WHERE { ?c wdt:P31 wd:Q3624078 ; wdt:P297 ?iso ; p:%s ?st . ?st pq:P580 ?start . FILTER NOT EXISTS { ?st pq:P582 ?e } }" % prop):
            latest[b["iso"]] = max(latest.get(b["iso"], ""), b["start"])
        since.update(latest)
        time.sleep(1.5)
    return since
