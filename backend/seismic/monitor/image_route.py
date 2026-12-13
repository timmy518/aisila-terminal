# """강진 모니터 영상 API."""
# import re
# import time

# from fastapi import APIRouter, HTTPException
# from fastapi.responses import Response

# from seismic.monitor.pictures import IMG, picture
# from seismic.monitor.times import parse

# router = APIRouter()

# RE_T = re.compile(r"^\d{14}$")


# @router.get("/img/{kind}/{t}")
# def quake_img(kind: str, t: str):
#     if kind not in IMG or not RE_T.match(t): raise HTTPException(status_code=404)
#     try: age = time.time() - parse(t).timestamp()
#     except ValueError: raise HTTPException(status_code=404)
#     if not -120 < age < 1800: raise HTTPException(status_code=404, detail="지금에서 30분 안의 그림만 줍니다")
#     try: body = picture(kind, t)
#     except RuntimeError as e: raise HTTPException(status_code=502, detail=str(e))
#     if body is None: raise HTTPException(status_code=404, detail="아직 그 그림이 없습니다")
#     return Response(body, media_type="image/gif", headers={"Cache-Control": "private, max-age=900"})
