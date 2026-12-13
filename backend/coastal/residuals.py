"""조위 예측과 관측의 차이."""
from coastal.quadratic import quad_pred

def residual(y):
    """마지막 15분의 어긋남(cm) 15개 — [t-105, t-15]분 2차식으로 내다본 값과의 차이. 자료가 모자라면 None"""
    if len(y) < 106: return None
    t = len(y) - 1; xs = list(range(t - 105, t - 14))
    pred = quad_pred([x - t for x in xs], [y[x] for x in xs], [x - t for x in range(t - 14, t + 1)])
    return [y[x] - p for x, p in zip(range(t - 14, t + 1), pred)]
