"""경기 침체 신호."""
from datetime import datetime, timedelta, timezone

from macro.fred import fred_series
from markets.cache import Cache
from markets.series import _thin

# (FRED 시리즈, 이름, 설명, 단위, 주의 기준, 경고 기준, 나쁜 방향). 기준값은 흔히 쓰는 경험칙이며 정답이 있는 값은 아니다
RECESSION_SIGNS = [
    ("SAHMREALTIME", "삼의 법칙", "실업률 3개월 평균이 최근 1년 저점보다 오른 폭. 0.5 이상이면 침체 진입 신호로 본다", "%p", 0.3, 0.5, "up"),
    ("RECPROUSM156N", "침체 확률 모형", "동행지표 4개로 추정한 침체 확률 (Chauvet-Piger)", "%", 10, 50, "up"),
    ("T10Y3M", "10년−3개월 금리차", "마이너스(역전)가 이어지면 침체가 뒤따른 경우가 많았다", "%p", 0.5, 0, "down"),
    ("NFCI", "금융여건지수", "시카고 연준. 0보다 크면 평균보다 돈줄이 조여 있다는 뜻", "", -0.3, 0, "up"),
    ("BAMLH0A0HYM2", "하이일드 스프레드", "투기등급 회사채와 국채의 금리 차이. 벌어질수록 신용 불안", "%p", 4.5, 6, "up"),
    ("IC4WSA", "신규 실업수당 (4주 평균)", "최근 26주 저점 대비 증가율로 판정한다", "건", 10, 20, "claims"),
    ("GDPNOW", "GDP 실시간 추정", "애틀랜타 연준이 추정한 이번 분기 성장률 (연율)", "%", 1, 0, "down"),
]


def load_recession():
    start = (datetime.now(timezone.utc) - timedelta(days=1100)).strftime("%Y-%m-%d")
    data = fred_series([sign[0] for sign in RECESSION_SIGNS], start)
    rows = []
    for sid, name, note, unit, warn, alert, bad in RECESSION_SIGNS:
        obs = data[sid]
        if not obs: continue
        value, extra = obs[-1][1], ""
        if bad == "claims":  # 수준이 아니라 저점 대비 얼마나 늘었는지로 본다
            rise = (value / min(v for _, v in obs[-26:]) - 1) * 100
            state, extra = "alert" if rise >= alert else "warn" if rise >= warn else "ok", f"저점 대비 {rise:+.0f}%"
        elif bad == "up":
            state = "alert" if value >= alert else "warn" if value >= warn else "ok"
        else:
            state = "alert" if value <= alert else "warn" if value <= warn else "ok"
        rows.append({"id": sid, "name": name, "note": note, "unit": unit, "value": value, "extra": extra, "date": obs[-1][0],
                     "state": state, "spark": _thin([v for _, v in obs[-260:]], 60)})
    if not rows: raise RuntimeError("침체 지표를 받지 못함")
    return rows


RECESSION = Cache("침체신호", load_recession, 6 * 3600, keep="fred_recession.json")
