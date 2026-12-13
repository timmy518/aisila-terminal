"""Tradytics 변동성 단위 판정."""
from options.values import _f


def uses_percent(rows):
    ivs = sorted(v for v in (_f(r.get("iv")) for r in rows) if v)
    pct = bool(ivs) and ivs[len(ivs) // 2] > 3  # IV 를 %로 주면(중간값이 300 을 넘으면) 소수로 바꾼다
    return pct
