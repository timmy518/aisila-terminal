"""국내 지도 지수와 숫자 해석."""

INDEXES = {"k200": ("KOSPI", 200, "코스피 200", ".KS"), "q150": ("KOSDAQ", 150, "코스닥 150", ".KQ")}  # 시장 · 종목 수 · 이름 · Yahoo 꼬리


def _num(v):
    try: return float(v)
    except (TypeError, ValueError): return 0.0
