# """강진 모니터 상태 요약."""
# import time

# from seismic.monitor.clock import CLOCK
# from seismic.monitor.history import EVENT, SHAKE
# from seismic.monitor.state import PICS
# from seismic.monitor.stations import PTS

# def status():
#     ev = EVENT["cur"]
#     return {"synced": CLOCK["offset"] is not None, "offset_s": round(CLOCK["offset"], 1) if CLOCK["offset"] is not None else None,
#             "synced_ago_s": round(time.time() - CLOCK["at"]) if CLOCK["at"] else None, "error": CLOCK["error"], "pictures": len(PICS),
#             "points": len(PTS["list"] or []), "points_error": PTS["error"], "shake_last": max(SHAKE) if SHAKE else None,
#             "event": {k: ev[k] for k in ("id", "last", "level", "n") if k in ev} if ev else None}
