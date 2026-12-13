# """강진 모니터 속보 조회."""
# from seismic.monitor.client import get
# from seismic.monitor.state import EEW

# EEW_FIELDS = ("report_time", "origin_time", "region_code", "region_name", "latitude", "longitude", "depth", "magunitude", "calcintensity",
#               "report_num", "report_id", "is_final", "is_cancel", "is_training", "alertflg")


# def eew_at(t):
#     """그 초의 긴급지진속보 (없으면 None). 같은 초는 한 번만 받는다"""
#     if t in EEW: return EEW[t]
#     body = get(f"/webservice/hypo/eew/{t}.json").json()
#     out = None
#     if (body.get("result") or {}).get("status") == "success" and body.get("report_time"):
#         out = {k: str(body.get(k) or "") for k in EEW_FIELDS}
#     if len(EEW) > 300: EEW.clear()
#     EEW[t] = out
#     return out
