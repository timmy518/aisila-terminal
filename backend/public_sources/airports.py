"""Passenger airport aggregates only. No per-flight filters or movement records."""
from datetime import datetime, timedelta, timezone

from public_sources.errors import SourceError
from public_sources.labels import label
from public_sources.transport import fetch_json

AIRPORTS = {
    "ICN":"인천", "GMP":"김포", "PUS":"김해", "CJU":"제주",
    "NRT":"나리타", "HND":"하네다", "HKG":"홍콩", "TPE":"타이베이", "SIN":"창이",
    "LHR":"히스로", "CDG":"파리", "FRA":"프랑크푸르트", "YYZ":"토론토",
    "JFK":"뉴욕 JFK", "LAX":"로스앤젤레스", "SFO":"샌프란시스코", "ORD":"시카고 오헤어",
    "ATL":"애틀랜타", "SEA":"시애틀", "BOS":"보스턴", "EWR":"뉴어크",
}
CHOICES = {k:k+" · "+v for k,v in AIRPORTS.items()}


def counts(query, credential):
    if query not in AIRPORTS:
        raise SourceError("input")
    day=(datetime.now(timezone.utc).date()-timedelta(days=1)).isoformat()
    data=fetch_json("fr24", "/api/flight-summary/count",
                    auth={"Authorization":"Bearer "+credential, "Accept-Version":"v1"},
                    params={"airports":"both:"+query, "flight_datetime_from":day+"T00:00:00",
                            "flight_datetime_to":day+"T23:59:59"})
    count=data.get("record_count")
    if type(count) is not int or count < 0:
        raise SourceError("format")
    return {"records":[{"key":query+day, "title":CHOICES[query], "date":day,
                        "fields":{"공항":query, "운항 요약 건수":count, "집계":"출발·도착 관련 · 첫 관측 기준 UTC"},
                        "url":"https://www.flightradar24.com/airports/"+query.lower()}],
            "caption":"Flightradar24 · 전일 운항 요약 건수 · 실제 이착륙 수 또는 지연율과 다를 수 있습니다."}


# Use ICAO codes for an unambiguous AeroAPI airport lookup.
ICAO = dict(zip(AIRPORTS, (
    "RKSI","RKSS","RKPK","RKPC","RJAA","RJTT","VHHH","RCTP","WSSS","EGLL","LFPG","EDDF",
    "CYYZ","KJFK","KLAX","KSFO","KORD","KATL","KSEA","KBOS","KEWR"
), strict=True))


def delays(query, credential):
    if query not in ICAO:
        raise SourceError("input")
    code = ICAO[query]
    data = fetch_json("aeroapi", "/aeroapi/airports/"+code+"/delays", auth={"x-apikey":credential})
    reasons = data.get("reasons")
    if not isinstance(reasons,list) or data.get("airport") not in (code,query):
        raise SourceError("format")
    # The provider reserves numeric durations for sorting. Do not expose them.
    fields = {"공항":code, "종류":label(data.get("category")), "상태":label(data.get("color"))}
    for i, entry in enumerate(reasons[:8],1):
        fields["지연 사유 "+str(i)] = label(entry.get("reason"))
    if not reasons:
        fields["지연 사유"] = "공항 단위 지연 사유 없음"
    return {"caption":"FlightAware · 공항 단위 공지 · 개별 항공편의 정시 여부는 별도 확인",
            "records":[{"key":code, "date":"", "title":CHOICES[query], "fields":fields,
                        "url":"https://www.flightaware.com/live/airport/"+code}]}
