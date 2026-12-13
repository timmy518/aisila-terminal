"""옵션 가격·내재변동성·그릭스 계산."""
import math

OPT_RATE = 0.04  # 화면 블랙-숄즈와 같은 금리 (배당 없음)


def _ncdf(x): return 0.5 * math.erfc(-x / math.sqrt(2))


def _npdf(x): return math.exp(-x * x / 2) / math.sqrt(2 * math.pi)


def _bs_price(kind, S, K, T, iv):
    if T <= 0 or iv <= 0: return max(0.0, S - K if kind == "C" else K - S)
    sd = iv * math.sqrt(T)
    d1 = (math.log(S / K) + (OPT_RATE + iv * iv / 2) * T) / sd
    d2, disc = d1 - sd, math.exp(-OPT_RATE * T)
    return S * _ncdf(d1) - K * disc * _ncdf(d2) if kind == "C" else K * disc * _ncdf(-d2) - S * _ncdf(-d1)


def _bs_iv(kind, S, K, T, price):
    """가격 → IV (이분법, 1%~500%). 시간가치가 없거나 범위 밖이면 None"""
    if T <= 0 or price <= 0 or S <= 0 or K <= 0: return None
    lo, hi = 0.01, 5.0
    if not _bs_price(kind, S, K, T, lo) < price < _bs_price(kind, S, K, T, hi): return None
    for _ in range(60):
        mid = (lo + hi) / 2
        if _bs_price(kind, S, K, T, mid) < price: lo = mid
        else: hi = mid
    return round((lo + hi) / 2, 4)


def _bs_greeks(kind, S, K, T, iv):
    """델타·감마·세타(하루당)·베가(IV 1%p 당) — 출처들과 같은 단위"""
    sd = iv * math.sqrt(T)
    d1 = (math.log(S / K) + (OPT_RATE + iv * iv / 2) * T) / sd
    d2, pdf, disc = d1 - sd, _npdf(d1), math.exp(-OPT_RATE * T)
    common = -S * pdf * iv / (2 * math.sqrt(T))
    theta = common - OPT_RATE * K * disc * _ncdf(d2) if kind == "C" else common + OPT_RATE * K * disc * _ncdf(-d2)
    return (round(_ncdf(d1) if kind == "C" else _ncdf(d1) - 1, 4), round(pdf / (S * sd), 5), round(theta / 365, 4), round(S * pdf * math.sqrt(T) / 100, 4))
