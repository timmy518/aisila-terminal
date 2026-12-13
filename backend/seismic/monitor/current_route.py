# """강진 모니터 현재 시각 API."""
# from datetime import timedelta

# from fastapi import APIRouter, HTTPException

# from seismic.monitor.clock import CLOCK, now_t
# from seismic.monitor.early import eew_at
# from seismic.monitor.frames import shake_at
# from seismic.monitor.stations import PTS
# from seismic.monitor.times import parse, stamp

# router = APIRouter()

# @router.get("/now")
# def quake_now(shake: int = 0):
#     try:
#         t = now_t()
#         eew = eew_at(t)
#     except RuntimeError as e: raise HTTPException(status_code=502, detail=str(e))
#     except ValueError: raise HTTPException(status_code=502, detail="강진 모니터의 답을 읽지 못했습니다")
#     out = {"t": t, "eew": eew, "sync_error": CLOCK["error"]}
#     if shake:
#         out["shake"], out["shake_error"] = None, PTS["error"]
#         try:
#             for cand in (t, stamp(parse(t) - timedelta(seconds=1))):  # 그 초의 그림이 아직 없으면 1초 앞의 것
#                 res = shake_at(cand)
#                 if res: out["shake"] = res; break
#         except RuntimeError as e: out["shake_error"] = str(e)
#         except Exception as e: out["shake_error"] = f"실시간 진도를 읽지 못했습니다 ({type(e).__name__})"
#     return out
