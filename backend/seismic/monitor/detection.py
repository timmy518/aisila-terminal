# """강진 사건의 시작과 종료."""
# from seismic.monitor.clusters import largest_cluster
# from seismic.monitor.event import update_event
# from seismic.monitor.history import EVENT, HIST
# from seismic.monitor.rising import rising_stations
# from seismic.monitor.stations import PTS
# from seismic.monitor.thresholds import EVENT_HOLD
# from seismic.monitor.times import parse

# def detect(t, vals):
#     """흔들리는 관측점과 흔들림 감지 (머리말의 규칙). → (흔들림 | None, 흔들리는 관측점 번호들)"""
#     lst, near = PTS["list"], PTS["near"]
#     active = rising_stations(HIST, vals)
#     best = largest_cluster(active, near, vals)
#     now, cur = parse(t), EVENT["cur"]
#     if best:
#         cur = EVENT["cur"] = update_event(t, now, cur, best, vals, lst)
#     if cur:
#         quiet = (now - parse(cur["last"])).total_seconds()
#         if quiet > EVENT_HOLD * 3:
#             EVENT["cur"] = cur = None
#         else:
#             cur["active"] = quiet <= 5
#             if not best: cur["top"], cur["now"] = [], None
#     return (dict(cur) if cur else None), active
