"""관제 실시간 자료 API."""
import time

from fastapi import APIRouter, HTTPException, Request

import its_quota
from monitoring.cache import ERRORS
from monitoring.registry import LIVE

router = APIRouter()

@router.get("/live/{name}")
def get_live(name: str, request: Request):
    if name not in LIVE: raise HTTPException(status_code=404, detail="없는 자료")
    q = {k: v for k, v in request.query_params.items() if k != "_by"}
    if name == "cams_kr" and request.headers.get("x-api-token"): q["_by"] = "cctv"  # 스크립트(내 PC의 CCTV 연구 수집)가 부른 것 — 국가교통정보센터 이달 한도에서 먼저 멈춘다
    try: return LIVE[name](q)
    except HTTPException: raise
    except Exception as e:
        if isinstance(e, its_quota.QuotaStop) or str(e).startswith("QuotaStop: "):  # 한도로 멈춘 까닭은 그대로 보여 준다 (열쇠·주소가 없는 글)
            text = str(e)[len("QuotaStop: "):] if str(e).startswith("QuotaStop: ") else str(e)
            ERRORS[name] = f"{time.strftime('%H:%M')} {text[:140]}"
            raise HTTPException(status_code=503, detail=f"{name}: {text}")
        ERRORS[name] = f"{time.strftime('%H:%M')} {type(e).__name__}: {str(e)[:100]}"
        raise HTTPException(status_code=502, detail=f"{name}: 받지 못했습니다 ({type(e).__name__})")
