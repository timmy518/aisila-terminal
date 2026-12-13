"""일본 쓰나미와 부표 상태 경로."""
from fastapi import APIRouter

from coastal.buoys.snapshot import dart_state
from coastal.japan.bulletins import tsunami_state

router = APIRouter(prefix="/jp/quake")


@router.get("/tsunami")
def tsunami():
    """지진 창의 쓰나미 칸: 기상청 발령 상태 + 이벤트 모드인 DART 부표"""
    try: dart = [r for r in dart_state() if r["mode"] == "event"]
    except Exception: dart = []
    return {"jma": tsunami_state(), "dart": dart}
