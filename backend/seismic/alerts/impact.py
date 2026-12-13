"""국외 지진 국내 영향 API."""
from fastapi import APIRouter

from monitoring.kr_quakes import kma_quakes

router = APIRouter()

@router.get("/kr_impact")
def kr_impact():
    rows, err = kma_quakes()
    return {"rows": [{"lon": r[0], "lat": r[1], "name": r[2], "mag": r[3], "int": r[4], "rem": r[6], "ts": r[7]} for r in rows if r[5] == "국외"], "error": err}
