"""USAspending obligations by completed US federal fiscal year."""
from datetime import datetime, timezone

from public_sources.errors import SourceError
from public_sources.observations import series
from public_sources.transport import fetch_json

CODES = {"grants":("02","03","04","05"), "contracts":("A","B","C","D")}
TYPES = {"grants":"미국 보조금 유형 · 약정액", "contracts":"미국 계약 유형 · 약정액"}


def recent_periods():
    today = datetime.now(timezone.utc).date()
    last = today.year if today.month >= 10 else today.year-1
    return {f"{k}-{y}":f"FY {y} · {label}" for y in range(last,last-5,-1) for k,label in TYPES.items()}


TOPICS = recent_periods()


def lookup(query, credential):
    if query not in TOPICS:
        raise SourceError("input")
    kind, fy = query.split("-")
    payload = {"group":"fiscal_year", "spending_level":"transactions",
               "filters":{"time_period":[{"start_date":f"{int(fy)-1}-10-01","end_date":fy+"-09-30"}],
                          "award_type_codes":list(CODES[kind])}}
    result = fetch_json("spending","/api/v2/search/spending_over_time/",post=payload)
    values = result.get("results")
    if result.get("group")!="fiscal_year" or not isinstance(values,list) or len(values)>1:
        raise SourceError("format")
    if values and str(values[0]["time_period"]["fiscal_year"]) != fy:
        raise SourceError("format")
    points = [{"date":fy+"-09-30","value":values[0]["aggregated_amount"] if values else None,
               "period":"FY "+fy,"flag":"" if values else "응답 없음"}]
    return series("us-"+kind,TYPES[kind],"USD","Y",points,"https://www.usaspending.gov/search",
                  source="USAspending.gov",detail="미국 회계연도 FY "+fy+" · 전년 10월~당년 9월. "+
                  "원계약 거래의 순의무부담액이며 실제 지급액과 다릅니다. 유형 코드 "+", ".join(CODES[kind])+
                  ". 연도별 비교는 같은 유형의 자료를 자료실에 담으세요.")
