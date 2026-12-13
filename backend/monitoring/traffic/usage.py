"""교통 정보 사용량 API."""
from fastapi import APIRouter

import its_feeds
import its_quota

router = APIRouter()

@router.get("/its/usage")
def get_its_usage():
    """국가교통정보센터 이달 쓴 양 (API별 — 대한민국 탭의 레이어 목록 아래에 보인다)"""
    return {**its_quota.status(), **its_feeds.status()}
