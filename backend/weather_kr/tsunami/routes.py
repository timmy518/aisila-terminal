"""기상청 지진해일 상태 경로."""
from fastapi import APIRouter

from weather_kr.tsunami.service import tsunami_state

router = APIRouter()

@router.get("/tsunami")
def get_tsunami():
    """기상청 지진해일 특보·정보의 지금 상태 — 대한민국 탭 쓰나미 알림 띠(atlas_quake.js)가 30초마다 부른다"""
    return tsunami_state()
