"""GDELT DOC timeline for fixed public topics. Do not request any articles."""
from datetime import date, datetime, timezone
import math
import re

from public_sources.errors import SourceError
from public_sources.transport import fetch_json

TOPICS = {"inflation":"물가 상승", "wildfire":"산불", "drought":"가뭄", "earthquake":"지진",
          "renewables":"재생에너지", "shipping":"해운", "unemployment":"실업"}


def _count(n):
    if type(n) not in (int, float) or not math.isfinite(n) or n != int(n) or not 0 <= n <= 10**12:
        raise SourceError("format")
    return int(n)


def lookup(query, credential):
    payload = fetch_json("gdelt", "/api/v2/doc/doc", params={
        "query":query, "mode":"timelinevolraw", "format":"json", "timespan":"3months"})
    series = payload.get("timeline")
    if not isinstance(series, list) or len(series) != 1:
        raise SourceError("format")
    obs = series[0].get("data")
    if not isinstance(obs, list) or len(obs) > 100:
        raise SourceError("format")
    today = datetime.now(timezone.utc).date()
    rows = {}
    for point in obs:
        raw = point.get("date")
        if not isinstance(raw, str) or not re.fullmatch(r"\d{8}T000000Z", raw):
            raise SourceError("format")
        when = date.fromisoformat(raw[:8])
        if when >= today:
            continue  # current UTC day may be partial
        key = when.isoformat()
        count = _count(point["value"])
        total = _count(point["norm"])
        if count > total or key in rows:
            raise SourceError("format")
        pct = f"{count*100/total:.5f}%" if total else "모집단 없음"
        rows[key] = {"date":key, "key":query+"-"+key, "title":TOPICS[query]+" · "+key,
                     "value":count if total else None, "fields":{
                         "관측값":str(count) if total else "결측", "전체 모니터링":str(total), "언급 비율":pct}}
    return {"caption":"GDELT DOC · 최근 3개월 · UTC 오늘 제외 · 전재 포함 가능",
            "series":{"id":"gdelt-"+query, "label":"기사량 · "+TOPICS[query], "unit":"건",
                      "frequency":"D", "period":"일별", "detail":"영문 주제어 "+query+
                      " · 언론 보도량은 독립 출처 수, 검색 관심도 또는 사건 수와 다릅니다."},
            "records":[rows[k] for k in sorted(rows,reverse=True)]}
