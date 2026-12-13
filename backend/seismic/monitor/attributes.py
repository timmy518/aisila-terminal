# """지진 속보 지도 표기."""
# from seismic.labels import SHINDO_KO
# from seismic.monitor.times import parse


# def attributes(e):
#     props = {"name": e.get("region_name") or "", "mag": e.get("magunitude") or "", "depth": e.get("depth") or "", "shindo": SHINDO_KO.get((e.get("calcintensity") or "").replace("弱", "-").replace("強", "+"), e.get("calcintensity") or ""),
#              "num": f"제{e.get('report_num') or ''}보" + (" · 최종" if e.get("is_final") == "true" else ""), "alert": ("경보" if e.get("alertflg") == "警報" else "예보") + (" · 훈련" if e.get("is_training") == "true" else ""),
#              "ts": int(parse(e["origin_time"]).timestamp())}
#     return props
