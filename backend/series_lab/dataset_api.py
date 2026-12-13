"""랩 자료집 계열 경로."""
import re

import requests
from fastapi import APIRouter, HTTPException

router = APIRouter()

@router.get("/dataset")
def dataset(code: str, q: str = ""):
    """DBnomics 자료집 안의 계열 목록 (검색에서 자료집을 고른 뒤 계열을 고를 때)."""
    if not re.match(r"^[\w.@-]+/[\w.@-]+$", code): raise HTTPException(status_code=400, detail="자료집 코드는 제공처/자료집 꼴입니다")
    res = requests.get(f"https://api.db.nomics.world/v22/series/{code}", params={"q": q.strip()[:60], "limit": 40, "observations": 0}, timeout=30)
    docs = ((res.json().get("series") or {}).get("docs") or []) if res.status_code == 200 else []
    return {"rows": [{"key": f"dbn:{code}/{d.get('series_code')}", "name": d.get("series_name") or d.get("series_code"), "note": d.get("@frequency") or ""} for d in docs]}
