"""Regional dashboard endpoints. Data sources and panels live under regional."""
from fastapi import APIRouter, HTTPException

from regional.catalog import REGIONS
from regional.live import LIVE_FN, live_data
from regional.snapshots import snapshot

router = APIRouter(prefix="/region")


@router.get("/{name}/live")
def get_region_live(name: str):
    """그 지역 화면을 보고 있는 동안 화면이 몇 초마다 부른다. 장이 열려 있으면 한국 3초·그 밖 5초, 닫혀 있으면 30초 동안은 만들어 둔 것을 그대로 준다 (보는 사람이 여럿이어도 출처로는 한 번만 간다)"""
    if name not in LIVE_FN: raise HTTPException(status_code=404, detail="장중 값이 없는 지역입니다")
    return live_data(name, get_region)


@router.get("/{name}")
def get_region(name: str):
    if name not in REGIONS: raise HTTPException(status_code=404, detail="없는 지역입니다")
    data, cache = snapshot(name)
    if not data: raise HTTPException(status_code=503, detail="자료를 받지 못했습니다" + (f" ({cache.error})" if cache.error else ""))
    return data
