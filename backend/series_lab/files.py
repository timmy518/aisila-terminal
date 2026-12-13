"""랩 화면 파일 경로."""
from fastapi import APIRouter

from ui.static import asset_response

router = APIRouter()

@router.get("/file/{name}")
def lab_file(name: str):
    """랩 화면의 스크립트·스타일 파일. 요청마다 읽으므로 저장하면 바로 반영된다."""
    return asset_response(name)
