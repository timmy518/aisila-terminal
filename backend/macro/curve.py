"""미 국채 금리 곡선."""
from datetime import datetime, timedelta, timezone

from macro.fred import fred_series
from markets.cache import Cache

CURVE_POINTS = [("DGS1MO", "1개월"), ("DGS3MO", "3개월"), ("DGS6MO", "6개월"), ("DGS1", "1년"), ("DGS2", "2년"),
                ("DGS5", "5년"), ("DGS10", "10년"), ("DGS30", "30년")]


def load_curve():
    """미 국채 수익률 곡선(현재와 약 한 달 전)과 장단기 금리차 추이."""
    start = (datetime.now(timezone.utc) - timedelta(days=400)).strftime("%Y-%m-%d")
    data = fred_series([sid for sid, _ in CURVE_POINTS] + ["T10Y2Y", "T10Y3M"], start)
    if any(len(data[sid]) < 23 for sid, _ in CURVE_POINTS): raise RuntimeError("국채 금리 자료 부족")
    last = lambda sid, back=1: data[sid][-back][1]
    return {"asof": data["DGS10"][-1][0],
            "points": [{"name": name, "now": last(sid), "month": last(sid, 22)} for sid, name in CURVE_POINTS],  # 22거래일 전 ≈ 한 달 전
            "spread2y": {"value": last("T10Y2Y"), "spark": [v for _, v in data["T10Y2Y"]]},
            "spread3m": {"value": last("T10Y3M")}}


CURVE = Cache("금리곡선", load_curve, 3600, keep="fred_curve.json")
