"""국제 조위 결측 검증."""
from coastal.residuals import residual as observations_residual
from coastal.smoothing import med3

def residual(g):
    """마지막 15분 어긋남(cm) — 마지막 106칸에 빈칸이 있으면 None"""
    seg = g[-106:]
    if len(seg) < 106 or any(v is None for v in seg): return None
    return observations_residual(med3(seg))
