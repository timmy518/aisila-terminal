# """강진 모니터 바탕 그림 API."""
# from fastapi import APIRouter, HTTPException
# from fastapi.responses import Response

# from seismic.monitor.client import get
# from seismic.monitor.state import KEEP

# router = APIRouter()

# STATIC = {"base": "/data/map_img/CommonImg/base_map_w.gif", "scale": "/data/map_img/ScaleImg/nied_jma_s_w_scale.gif"}


# @router.get("/static/{name}")
# def quake_static(name: str):
#     if name not in STATIC: raise HTTPException(status_code=404)
#     if name not in KEEP:
#         try: res = get(STATIC[name], timeout=15)
#         except RuntimeError as e: raise HTTPException(status_code=502, detail=str(e))
#         if res.status_code != 200 or not res.content.startswith(b"GIF"): raise HTTPException(status_code=502, detail="강진 모니터의 바탕 그림을 받지 못했습니다")
#         KEEP[name] = res.content
#     return Response(KEEP[name], media_type="image/gif", headers={"Cache-Control": "private, max-age=86400"})
