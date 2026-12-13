"""국제 조위 자료 결측 구간 보간."""
from coastal.ioc.rules import GAP_FILL


def interpolate(m):
    if not m: return [], None
    t0, t1 = min(m), max(m)
    out, last = [], None
    for t in range(t0, t1 + 1):
        if t in m: out.append(m[t]); last = t; continue
        nxt = next((u for u in range(t + 1, min(t + GAP_FILL, t1) + 1) if u in m), None)
        out.append(m[last] + (m[nxt] - m[last]) * (t - last) / (nxt - last) if last is not None and nxt is not None and nxt - last <= GAP_FILL else None)
    return out, t1 * 60
