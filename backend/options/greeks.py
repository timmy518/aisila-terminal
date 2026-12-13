"""옵션 내재변동성과 민감도 보완."""
from options.pricing import _bs_greeks, _bs_iv


def fill_greeks(key, r, spot, T, n):
    if r[6] is None and r[1] > 0 and r[2] > 0:
        r[6] = _bs_iv(key[2], spot, key[3], T, (r[1] + r[2]) / 2)
        if r[6]: n["iv"] += 1
    if r[6]:
        g = _bs_greeks(key[2], spot, key[3], T, r[6])
        r[7], r[8], r[9], r[10] = (r[7] if r[7] is not None else g[0]), g[1], (r[9] if r[9] is not None else g[2]), (r[10] if r[10] is not None else g[3])
        n["greeks"] += 1
