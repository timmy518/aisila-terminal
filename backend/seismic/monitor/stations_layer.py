# """실시간 진도 지도 행."""
# from datetime import timedelta

# from seismic.labels import PREF_KO
# from seismic.monitor.clock import now_t
# from seismic.monitor.frames import shake_at
# from seismic.monitor.intensity import rt_class
# from seismic.monitor.stations import PTS
# from seismic.monitor.times import parse, stamp

# def layer_shake(q):
#     """레이어 '실시간 진도' — 진도 1 이상(실시간 진도 0.5 이상)과 오르는 중인 관측점"""
#     cols = ["lon", "lat", "v", "shindo", "name", "pref", "code", "rising"]
#     try:
#         t = now_t()
#         res = shake_at(t) or shake_at(stamp(parse(t) - timedelta(seconds=1)))
#     except RuntimeError as e:
#         return {"cols": cols, "rows": [], "every": 5, "error": str(e)}
#     if not res: return {"cols": cols, "rows": [], "every": 1, "error": PTS["error"]}
#     lst, rising = PTS["list"], set(res["rising"])
#     rows = [[lst[i][5], lst[i][4], round(v, 1), rt_class(v), lst[i][1], PREF_KO[lst[i][2]] if lst[i][2] < len(PREF_KO) else "", lst[i][0], 1 if i in rising else 0]
#             for i, v in sorted(res["pts"], key=lambda x: x[1])]  # 센 곳이 위에 그려지게
#     return {"cols": cols, "rows": rows, "every": 1, "ts": int(parse(res["t"]).timestamp())}
