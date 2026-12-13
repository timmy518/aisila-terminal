# """관측 사건 범위와 최대 진도."""
# from seismic.monitor.distance import km
# from seismic.monitor.thresholds import APART_KM, EVENT_HOLD
# from seismic.monitor.times import parse


# def update_event(t, now, cur, best, vals, lst):
#     top = sorted(best, key=lambda j: -vals[j])
#     lats, lons = [lst[j][4] for j in best], [lst[j][5] for j in best]
#     box = [min(lons), min(lats), max(lons), max(lats)]
#     level = vals[top[0]]
#     far = cur is not None and km((lst[top[0]][4], lst[top[0]][5]), (cur["first"][1], cur["first"][0])) > APART_KM  # 멀리 떨어진 곳의 흔들림은 따로
#     if cur is None or far or (now - parse(cur["last"])).total_seconds() > EVENT_HOLD:
#         cur = {"id": t, "start": t, "last": t, "level": level, "bbox": box, "first": [lst[top[0]][5], lst[top[0]][4]], "n": len(best)}
#     else:
#         ob = cur["bbox"]
#         cur.update(last=t, level=max(cur["level"], level), n=max(cur["n"], len(best)), bbox=[min(ob[0], box[0]), min(ob[1], box[1]), max(ob[2], box[2]), max(ob[3], box[3])])
#     cur["top"] = [[j, vals[j]] for j in top[:6]]
#     cur["now"] = level
#     return cur
