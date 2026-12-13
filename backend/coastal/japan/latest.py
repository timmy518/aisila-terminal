"""일본 쓰나미 발표별 최신 기록 선택."""
from coastal.japan.values import kind_of


def latest(lst):
    last = {}  # (eid, VTSE41/51/52) -> 마지막 발표
    for x in sorted(lst if isinstance(lst, list) else [], key=lambda x: str(x.get("rdt") or "")):
        k = kind_of(x.get("json"))
        if x.get("eid") and k: last[(x["eid"], k)] = x
    return last
