"""국내 지도 기간 등락률과 비교 종가."""


def period_returns(series, today, ref, price):
    base = [c for d, c in series if d < today]  # 오늘 이전 종가만 사용한다.
    closes = [c for d, c in series if not ref or d < ref]  # 기준일(가격의 거래일)을 뺀 앞날 종가들
    chg = lambda k: round((price / closes[-k] - 1) * 100, 2) if price and len(closes) >= k and closes[-k] else None
    return chg(5), chg(20), base[-5] if len(base) >= 5 and base[-5] else None, base[-20] if len(base) >= 20 and base[-20] else None
