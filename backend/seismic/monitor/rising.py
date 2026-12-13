# """관측점별 진도 상승 판정."""
# from seismic.monitor.thresholds import FLOOR, RISE


# def rising_stations(history, vals):
#     frames = [f[1] for f in history]
#     active = []
#     if len(frames) >= 6:
#         base = frames[:-3][-7:]  # 4~10초 전
#         for i, v in enumerate(vals):
#             if v is None or v < FLOOR: continue
#             old = [f[i] for f in base if f[i] is not None]
#             if len(old) >= 3 and v - min(old) >= RISE: active.append(i)
#     return active
