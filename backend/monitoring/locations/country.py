"""국가별 정보 조립."""
import re

from fastapi import HTTPException

from monitoring.datasets.storage import read_set
from monitoring.locations.indicators import wb_country
from monitoring.locations.travel import live_advisories
from monitoring.topics.map import live_news
from monitoring.topics.trends import trends
from monitoring.topics.wiki import wiki_top

def live_country(q):
    """나라 하나의 묶음 정보: 주요 인물, 여행경보, 인기 검색어, 많이 본 위키 문서, 그 나라를 가리키는 뉴스."""
    iso = re.sub(r"[^A-Za-z]", "", q.get("iso", "")).upper()[:2]
    land = next((r for r in read_set("countries")["rows"] if r[0] == iso), None)
    if not land: raise HTTPException(status_code=404, detail="없는 나라")
    out = {"iso": iso, "name": land[2], "en": land[3], "capital": land[8], "pop": land[6], "at": [land[4], land[5]], "people": [], "trends": [], "wiki": [], "news": [], "stats": []}
    try: out["people"] = [{"name": r[2], "role": r[3], "en": r[6], "img": r[7]} for r in read_set("people")["rows"] if r[5] == iso]
    except Exception: pass
    for field, fn in (("trends", lambda: trends(iso)), ("wiki", lambda: wiki_top(iso)), ("advisory", lambda: live_advisories({}).get(iso)), ("stats", lambda: wb_country(iso))):
        try: out[field] = fn()
        except Exception: pass
    try: out["news"] = [{"title": r[2], "link": r[5], "src": r[7], "ts": r[4]} for r in sorted((r for r in live_news({})["rows"] if r[6] in (land[2], land[8])), key=lambda r: -r[4])[:25]]
    except Exception: pass
    return out
