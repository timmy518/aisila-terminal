"""종가 정리·표본 추출."""

def _closes(v):
    return [c for c in (v.get("close") or []) if c is not None]


def _thin(vals, n=60):
    """스파크라인용으로 점 개수를 줄인다 (마지막 값은 유지)."""
    if len(vals) <= n: return vals
    step = len(vals) / n
    return [vals[int(i * step)] for i in range(n)] + [vals[-1]]
