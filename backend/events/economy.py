"""국가별 경제 발표 일자."""
from datetime import timedelta

from events.nasdaq import _nasdaq

# 미국 일정 중 주요 지표: 이벤트 이름 -> (표시 이름, 중요도 3=상 2=중). 여기 없는 일정은 중요도 1(전체 보기에서만 보임)
CAL_EVENTS = {
    "Nonfarm Payrolls": ("비농업 고용", 3), "Unemployment Rate": ("실업률", 3), "Average Hourly Earnings": ("평균 시간당 임금", 2),
    "CPI": ("소비자물가 CPI", 3), "Core CPI": ("근원 CPI", 3), "PPI": ("생산자물가 PPI", 2), "Core PPI": ("근원 PPI", 2),
    "Core PCE Price Index": ("근원 PCE 물가", 3), "PCE Price index": ("PCE 물가", 2), "Personal Spending": ("개인소비지출", 2),
    "Fed Interest Rate Decision": ("FOMC 금리 결정", 3), "FOMC Press Conference": ("FOMC 기자회견", 3), "FOMC Meeting Minutes": ("FOMC 의사록", 2),
    "GDP": ("GDP 성장률", 3), "Retail Sales": ("소매판매", 3), "Core Retail Sales": ("근원 소매판매", 2),
    "ISM Manufacturing PMI": ("ISM 제조업 PMI", 3), "ISM Non-Manufacturing PMI": ("ISM 서비스업 PMI", 3),
    "Initial Jobless Claims": ("신규 실업수당 청구", 2), "JOLTS Job Openings": ("JOLTS 구인건수", 2), "ADP Nonfarm Employment Change": ("ADP 민간고용", 2),
    "CB Consumer Confidence": ("CB 소비자신뢰지수", 2), "Michigan Consumer Sentiment": ("미시간대 소비심리", 2),
    "Durable Goods Orders": ("내구재 주문", 2), "Industrial Production": ("산업생산", 2),
    "Existing Home Sales": ("기존주택 판매", 2), "New Home Sales": ("신규주택 판매", 2), "Housing Starts": ("주택 착공", 2),
}
CAL_COUNTRIES = {"United States": "미국", "Euro Zone": "유로존", "Germany": "독일", "France": "프랑스", "Italy": "이탈리아", "Spain": "스페인",
                 "United Kingdom": "영국", "Japan": "일본", "China": "중국", "South Korea": "한국", "Canada": "캐나다", "Australia": "호주",
                 "Switzerland": "스위스", "India": "인도"}


def _econ_day(day):
    """하루치 경제일정. 나스닥 일정표는 날짜가 하루씩 밀려 있어서 다음 날짜로 조회해야 하고, 시각은 미 동부 기준이다."""
    merged = {}
    for row in _nasdaq(f"economicevents?date={(day + timedelta(days=1)).isoformat()}").get("rows") or []:
        country, name = CAL_COUNTRIES.get(row.get("country")), row.get("eventName", "")
        if not country or not name: continue
        rule = (CAL_EVENTS.get(name) or (("연준 의장 발언", 3) if name.startswith("Fed Chair") else None)) if country == "미국" else None
        title, level = rule or (name, 1)
        # 같은 이름이 전월비·전년비로 두 번 오면 한 줄로 합친다
        event = merged.setdefault((row.get("gmt", ""), country, name), {"date": day.isoformat(), "time": row.get("gmt", ""), "country": country,
                                                                        "title": title, "level": level, "actual": [], "forecast": [], "previous": []})
        for key, field in (("actual", "actual"), ("forecast", "consensus"), ("previous", "previous")):
            value = (row.get(field) or "").replace("&nbsp;", "").strip()
            if value and value not in event[key]: event[key].append(value)
    return [{**e, "actual": " / ".join(e["actual"]), "forecast": " / ".join(e["forecast"]), "previous": " / ".join(e["previous"])}
            for e in merged.values()]
