"""국내 금리 시계열."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

from regional.calendar_time import KST
from regional.korea.ecos import ecos_series
from regional.memo import memo

KR_RATES = [("010190000", "1년"), ("010195000", "2년"), ("010200000", "3년"), ("010200001", "5년"), ("010210000", "10년"), ("010220000", "20년"), ("010230000", "30년"),
            ("010101000", "콜"), ("010502000", "CD"), ("010300000", "AA-"), ("010320000", "BBB-")]  # ECOS 817Y002 '시장금리(일별)'의 항목 번호


def kr_rates():
    """국고채·콜·CD·회사채 금리 일별 (최근 300일쯤) + 기준금리"""
    def load():
        today = datetime.now(KST)
        start, end = (today - timedelta(days=300)).strftime("%Y%m%d"), today.strftime("%Y%m%d")
        with ThreadPoolExecutor(max_workers=4) as pool:
            series = list(pool.map(lambda c: ecos_series("817Y002", "D", c[0], start, end), KR_RATES))
        out = {name: s for (_, name), s in zip(KR_RATES, series)}
        out["기준"] = ecos_series("722Y001", "D", "0101000", start, end)
        return out
    return memo("kr_rates", 3600, load)
