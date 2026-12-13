# """강진 관측점 인접 목록."""
# from seismic.monitor.distance import km
# from seismic.monitor.thresholds import NEAR_KM


# def neighbors(lst):
#     cell = {}
#     for i, p in enumerate(lst): cell.setdefault((int(p[4] / 0.6), int(p[5] / 0.6)), []).append(i)
#     near = []
#     for i, p in enumerate(lst):
#         gy, gx = int(p[4] / 0.6), int(p[5] / 0.6)
#         near.append([j for dy in (-1, 0, 1) for dx in (-1, 0, 1) for j in cell.get((gy + dy, gx + dx), ())
#                      if j != i and km((p[4], p[5]), (lst[j][4], lst[j][5])) <= NEAR_KM])
#     return near
