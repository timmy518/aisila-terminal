# """강진 모니터 관측점 API."""
# from fastapi import APIRouter, HTTPException

# from seismic.monitor.stations import PTS, points

# router = APIRouter()

# @router.get("/points")
# def quake_points():
#     lst = points()
#     if not lst: raise HTTPException(status_code=503, detail=PTS["error"] or "관측점 목록이 없습니다")
#     return {"source": PTS["about"], "points": [[p[0], p[1], p[2], p[3], p[4], p[5]] for p in lst]}
