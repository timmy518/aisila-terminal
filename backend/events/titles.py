"""경제 일정 한글 표기."""

CAL_KO = {
    "Non-Farm Employment Change": "비농업 고용", "Unemployment Rate": "실업률", "Unemployment Claims": "신규 실업수당 청구",
    "Average Hourly Earnings": "평균 시간당 임금", "ADP Non-Farm Employment Change": "ADP 민간고용",
    "JOLTS Job Openings": "JOLTS 구인건수", "CPI": "소비자물가(CPI)", "Core CPI": "근원 CPI", "PPI": "생산자물가(PPI)",
    "Core PPI": "근원 PPI", "Core PCE Price Index": "근원 PCE 물가", "Retail Sales": "소매판매",
    "Core Retail Sales": "근원 소매판매", "ISM Manufacturing PMI": "ISM 제조업 PMI", "ISM Services PMI": "ISM 서비스업 PMI",
    "Advance GDP": "GDP 속보치", "Prelim GDP": "GDP 잠정치", "Final GDP": "GDP 확정치",
    "Federal Funds Rate": "기준금리 결정", "FOMC Statement": "FOMC 성명", "FOMC Meeting Minutes": "FOMC 의사록",
    "FOMC Press Conference": "FOMC 기자회견", "FOMC Economic Projections": "FOMC 경제전망",
    "CB Consumer Confidence": "CB 소비자신뢰지수", "Prelim UoM Consumer Sentiment": "미시간대 소비심리(잠정)",
    "Bank Holiday": "휴장",
}
CAL_SUFFIX = {"m/m": "전월비", "y/y": "전년비", "q/q": "전분기비"}


def _cal_title(title):
    base, _, suffix = title.rpartition(" ")
    if suffix in CAL_SUFFIX and base in CAL_KO: return f"{CAL_KO[base]} {CAL_SUFFIX[suffix]}"
    return CAL_KO.get(title, title)
