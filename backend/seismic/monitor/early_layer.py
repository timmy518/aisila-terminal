# """지진 속보 지도 응답."""
# import re

# from seismic.monitor.attributes import attributes
# from seismic.monitor.clock import now_t
# from seismic.monitor.early import eew_at
# from seismic.monitor.features import wave_features
# from seismic.monitor.times import parse

# def layer_eew(q):
#     """레이어 '긴급지진속보' — 진앙(작은 원)과 지금쯤 P파·S파가 닿았을 원 (일정 속도 어림, 공식 계산이 아니다). 발생 5분 뒤까지"""
#     empty = {"type": "FeatureCollection", "features": [], "every": 1}
#     try:
#         t = now_t(); e = eew_at(t)
#     except (RuntimeError, ValueError):
#         return dict(empty, every=5)
#     if not e or e.get("is_cancel") == "true" or not e.get("origin_time"): return empty
#     try:
#         sec = (parse(t) - parse(e["origin_time"])).total_seconds()
#         lat, lon = float(e["latitude"]), float(e["longitude"])
#     except (ValueError, TypeError):
#         return empty
#     if not 0 <= sec <= 300: return empty
#     depth = float(re.sub(r"[^\d.]", "", e.get("depth") or "") or 10)
#     props = attributes(e)
#     feats = wave_features(lon, lat, sec, depth, props)
#     return {"type": "FeatureCollection", "features": feats, "every": 1}
