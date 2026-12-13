"""경제지표 카드."""
from datetime import datetime, timedelta, timezone

from macro.fred import fred_series
from macro.observations import _transform
from markets.cache import Cache

# 묶음마다 (FRED 시리즈, 이름, 변환, 단위, 소수 자리, 나눌 값).
# 변환 — level: 값 그대로 / yoy: 전년 동월비 % / mom: 전월비 % / diff: 전월 대비 증감
INDICATOR_GROUPS = [
    ("main", "주요", [
        ("UNRATE", "실업률", "level", "%", 1, 1),
        ("PAYEMS", "비농업 고용", "diff", "K", 0, 1),
        ("CPIAUCSL", "소비자물가 CPI", "yoy", "%", 1, 1),
        ("CPILFESL", "근원 CPI", "yoy", "%", 1, 1),
        ("PCEPILFE", "근원 PCE", "yoy", "%", 1, 1),
        ("PPIFIS", "생산자물가 PPI", "yoy", "%", 1, 1),
        ("RSAFS", "소매판매", "mom", "%", 1, 1),
        ("INDPRO", "산업생산", "mom", "%", 1, 1),
        ("A191RL1Q225SBEA", "실질 GDP (연율)", "level", "%", 1, 1),
        ("UMCSENT", "미시간 소비심리", "level", "", 1, 1),
    ]),
    ("jobs", "고용", [
        ("PAYEMS", "비농업 고용", "diff", "K", 0, 1),
        ("UNRATE", "실업률", "level", "%", 1, 1),
        ("U6RATE", "광의 실업률 (U-6)", "level", "%", 1, 1),
        ("CIVPART", "경제활동참가율", "level", "%", 1, 1),
        ("CES0500000003", "시간당 임금", "yoy", "%", 1, 1),
        ("AWHAETP", "주당 근로시간", "level", "시간", 1, 1),
        ("JTSJOL", "구인 건수", "level", "M", 2, 1000),
        ("JTSQUR", "자발적 퇴사율", "level", "%", 1, 1),
        ("ICSA", "신규 실업수당 청구", "level", "K", 0, 1000),
        ("CCSA", "계속 실업수당 청구", "level", "K", 0, 1000),
    ]),
    ("prices", "물가", [
        ("CPIAUCSL", "소비자물가 CPI", "yoy", "%", 1, 1),
        ("CPILFESL", "근원 CPI", "yoy", "%", 1, 1),
        ("CUSR0000SAH1", "주거비", "yoy", "%", 1, 1),
        ("CPIENGSL", "에너지", "yoy", "%", 1, 1),
        ("CPIUFDSL", "식품", "yoy", "%", 1, 1),
        ("CUSR0000SACL1E", "근원 상품", "yoy", "%", 1, 1),
        ("CUSR0000SASLE", "근원 서비스", "yoy", "%", 1, 1),
        ("PCEPILFE", "근원 PCE", "yoy", "%", 1, 1),
        ("PPIFIS", "생산자물가 PPI", "yoy", "%", 1, 1),
        ("MICH", "기대인플레이션 (1년)", "level", "%", 1, 1),
    ]),
]
FRED_EXTRA =["DFEDTARL", "DFEDTARU", "DFF", "BAMLH0A0HYM2"]  # 기준금리 목표 범위 하단·상단, 실효 연방기금금리, 하이일드 스프레드


def load_indicators():
    start = (datetime.now(timezone.utc) - timedelta(days=1300)).strftime("%Y-%m-%d")  # 전년비 2년 치를 그리려면 3년 넘게 필요
    ids = list(dict.fromkeys([item[0] for _, _, items in INDICATOR_GROUPS for item in items] + FRED_EXTRA))
    data = fred_series(ids, start)

    groups = []
    for key, title, items in INDICATOR_GROUPS:
        cards = []
        for sid, name, mode, unit, digits, scale in items:
            vals = [(d, round(v / scale, digits)) for d, v in _transform(data[sid], mode)][-24:]
            if len(vals) < 2: continue
            gap = (datetime.fromisoformat(vals[-1][0]) - datetime.fromisoformat(vals[-2][0])).days
            cards.append({"id": sid, "name": name, "unit": unit, "digits": digits, "signed": mode == "diff",
                          "freq": "q" if gap > 80 else "w" if gap < 10 else "m",  # 분기·주간·월간 (기준 시점 표기에 쓴다)
                          "date": vals[-1][0], "value": vals[-1][1], "prev": vals[-2][1], "spark": [v for _, v in vals]})
        groups.append({"key": key, "name": title, "cards": cards})
    if not groups[0]["cards"]: raise RuntimeError("경제지표를 받지 못함")
    last = lambda sid, back=1: data[sid][-back][1] if len(data[sid]) >= back else None
    return {"groups": groups, "target": [last("DFEDTARL"), last("DFEDTARU")], "effr": last("DFF"),
            "hy_spread": last("BAMLH0A0HYM2"), "hy_spread_prev": last("BAMLH0A0HYM2", 21)}


INDICATOR =Cache("경제지표", load_indicators, 3600, keep="fred_indicators.json")  # FRED 넷은 마지막 값을 디스크에 (재시작·FRED 장애 때 그 값으로)
