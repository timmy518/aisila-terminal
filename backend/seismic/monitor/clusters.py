# """서로 연결된 관측점 묶음."""
# from seismic.monitor.thresholds import MIN_PTS


# def largest_cluster(active, near, vals):
#     on, seen, best = set(active), set(), None
#     for i in active:  # 이어진 무리 (NEAR_KM 안에서 이어짐)
#         if i in seen: continue
#         group, todo = [], [i]
#         seen.add(i)
#         while todo:
#             j = todo.pop(); group.append(j)
#             for k in near[j]:
#                 if k in on and k not in seen: seen.add(k); todo.append(k)
#         if len(group) >= MIN_PTS and (best is None or (len(group), max(vals[j] for j in group)) > (len(best), max(vals[j] for j in best))): best = group
#     return best
