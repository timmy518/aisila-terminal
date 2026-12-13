"""기상청 자료 목록 경로."""
from fastapi import APIRouter

from weather_kr.catalog import catalog
from weather_kr.usage import usage

router = APIRouter()

@router.get("/catalog")
def get_catalog():
    """자료실의 API 목록 (한 줄: 번호, 분류, 하위 분류, 묶음, 이름, 응답 종류, 주소 끝). 사용량도 같이"""
    return {"items": catalog()["list"], "usage": usage()}
