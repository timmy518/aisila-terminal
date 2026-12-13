"""한반도 주변 지진 비교 레이어."""
import jp_quake
from monitoring.kr_quakes import kma_quakes
from seismic.alerts.markers import comparison_features

def layer_kr_jma(q):
    """레이어 '일본 기상청 진원 (한반도 주변)' — 일본 기상청 진원 표지 + 한국 기상청 진원으로 잇는 선"""
    try: jma = jp_quake.layer_jma({}).get("rows") or []
    except Exception: jma = []
    krows, err = kma_quakes()
    feats = comparison_features(jma, krows)
    out = {"type": "FeatureCollection", "features": feats, "every": 60}
    if err: out["note"] = err
    return out
