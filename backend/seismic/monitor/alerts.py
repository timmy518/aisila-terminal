# """실사용 강진 모니터 속보 알림."""

# import jp_quake
# from seismic.alerts.criteria import JP_SHINDO
# from seismic.labels import SHINDO_KO
# from seismic.monitor.alert_cache import eew_now

# def append_early(out, now):
#     e = eew_now()
#     if e and e.get("is_cancel") != "true" and e.get("is_training") != "true" and e.get("origin_time"):
#         ci = (e.get("calcintensity") or "").replace("弱", "-").replace("強", "+")
#         if e.get("alertflg") == "警報" or ci in JP_SHINDO:
#             try: lat, lon = float(e["latitude"]), float(e["longitude"])
#             except (TypeError, ValueError, KeyError): lat = lon = None
#             try: ts = int(jp_quake.parse(e["origin_time"]).timestamp())
#             except Exception: ts = int(now)
#             out.append({"id": f"jpeew:{e.get('report_id')}", "kind": "jp_eew", "level": 3, "region": "jp", "lat": lat, "lon": lon, "ts": ts,
#                         "title": f"일본 긴급지진속보 ({'경보' if e.get('alertflg') == '警報' else '예보'}) · 예상 최대 진도 {SHINDO_KO.get(ci, ci or '?')}",
#                         "body": f"{e.get('region_name') or ''} · M{e.get('magunitude') or '?'} · 깊이 {e.get('depth') or '?'} · 강진 모니터가 받은 기상청 속보"})
