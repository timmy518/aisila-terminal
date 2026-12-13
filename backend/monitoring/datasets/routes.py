"""관제 자료 파일 API."""
import re

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from monitoring.datasets.storage import ensure_set

router = APIRouter()

@router.get("/set/{name}")
def get_set(name: str):
    if name.lower() in {"cables", "landing"}: raise HTTPException(status_code=404, detail="게시용에서 제외된 자료")
    if not re.match(r"^[\w-]{1,40}$", name): raise HTTPException(status_code=404)
    with open(ensure_set(name), "rb") as f: return Response(f.read(), media_type="application/json", headers={"Cache-Control": "max-age=600"})
