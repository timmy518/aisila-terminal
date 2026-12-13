"""30일 내재변동성 분산 보간."""
import math


def interpolate_iv30(pts):
    if not pts: return None
    want, lower, upper = 30 / 365, [p for p in pts if p[0] <= 30 / 365], [p for p in pts if p[0] >= 30 / 365]
    if lower and upper:
        (t1, v1), (t2, v2) = max(lower), min(upper)
        if t2 <= t1: return round(v1 * 100, 2)
        w = v1 * v1 * t1 + (v2 * v2 * t2 - v1 * v1 * t1) * (want - t1) / (t2 - t1)
        return round(math.sqrt(max(w, 0) / want) * 100, 2)
    return round(min(pts, key=lambda p: abs(p[0] - want))[1] * 100, 2)
