"""기상청 사용량 경로."""
from fastapi import APIRouter

from weather_kr.usage import usage

router = APIRouter()

@router.get("/usage")
def get_usage(): return usage()
