"""관제 이미지 응답 API."""
import time
from urllib.parse import urlparse

import requests
from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from monitoring.datasets.storage import read_set
from monitoring.http import BROWSER

router = APIRouter()

CAM_HOSTS = {"at": 0.0, "hosts": set()}


@router.get("/cam")
def get_cam(u: str):
    """카메라 그림을 대신 받아 준다 (http 주소라 브라우저가 못 여는 경우). 카메라 목록에 있는 곳의 주소만 받는다."""
    if time.time() - CAM_HOSTS["at"] > 3600:
        CAM_HOSTS.update(at=time.time(), hosts={urlparse(r[4]).hostname for r in read_set("cams")["rows"]})
    target = urlparse(u)
    if target.scheme not in ("http", "https") or target.hostname not in CAM_HOSTS["hosts"]: raise HTTPException(status_code=403, detail="목록에 없는 카메라")
    try: res = requests.get(u, headers=BROWSER, timeout=15, stream=True)
    except Exception: raise HTTPException(status_code=502, detail="카메라가 응답하지 않습니다")
    body = res.raw.read(6_000_000, decode_content=True)
    if res.status_code != 200 or not res.headers.get("content-type", "").startswith("image/"): raise HTTPException(status_code=502, detail="그림이 아닙니다")
    return Response(body, media_type=res.headers["content-type"], headers={"Cache-Control": "no-store"})
