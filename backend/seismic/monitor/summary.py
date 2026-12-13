# """관측 시각별 진도 요약."""
# from seismic.monitor.thresholds import SHOW_FROM


# def frame_summary(t, vals, active, ev):
#     ok = [(v, i) for i, v in enumerate(vals) if v is not None]
#     top = max(ok) if ok else None
#     act = set(active)
#     res = {"t": t, "max": [top[1], top[0]] if top else None, "n1": sum(1 for v, _ in ok if v >= 0.5), "n": len(ok),
#            "pts": [[i, v] for v, i in ok if v >= SHOW_FROM or i in act], "rising": sorted(act), "event": ev}
#     return res
