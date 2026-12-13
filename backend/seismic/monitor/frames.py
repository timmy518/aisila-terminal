# """강진 영상 처리 순서."""
# from seismic.monitor.detection import detect
# from seismic.monitor.history import EVENT, HIST, SHAKE
# from seismic.monitor.pictures import picture
# from seismic.monitor.pixels import read_image
# from seismic.monitor.state import SLOCK
# from seismic.monitor.stations import points
# from seismic.monitor.summary import frame_summary
# from seismic.monitor.times import parse

# def shake_at(t):
#     """그 초의 실시간 진도 요약 (그림이 아직 없으면 None). 같은 초는 한 번만 셈한다"""
#     with SLOCK:
#         if t in SHAKE: return SHAKE[t]
#         lst = points()
#         if not lst: return None
#         body = picture("rt", t)
#         if body is None: return None
#         vals = read_image(body, lst)
#         if HIST and t <= HIST[-1][0]:
#             ev, active = (dict(EVENT["cur"]) if EVENT["cur"] else None), []  # 늦게 온 초: 이력에 넣지 않는다
#         else:
#             if HIST and (parse(t) - parse(HIST[-1][0])).total_seconds() > 3: HIST.clear()  # 이어지지 않으면 처음부터
#             ev, active = detect(t, vals)
#             HIST.append((t, vals))
#         res = frame_summary(t, vals, active, ev)
#         if len(SHAKE) > 30:
#             for old in sorted(SHAKE)[:15]: del SHAKE[old]
#         SHAKE[t] = res
#         return res
