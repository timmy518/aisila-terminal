# """지진파 도달 범위와 진앙 도형."""
# import math

# from seismic.monitor.ring import ring
# from seismic.monitor.velocity import VP, VS


# def wave_features(lon, lat, sec, depth, props):
#     feats = []
#     for kind, v in (("S", VS), ("P", VP)):
#         r2 = (v * sec) ** 2 - depth ** 2
#         if r2 > 0: feats.append({"type": "Feature", "properties": dict(props, kind=kind), "geometry": {"type": "Polygon", "coordinates": [ring(lon, lat, math.sqrt(r2))]}})
#     feats.append({"type": "Feature", "properties": dict(props, kind="epi"), "geometry": {"type": "Polygon", "coordinates": [ring(lon, lat, 6, 24)]}})
#     return feats
