"""랩 탭의 시계열, 자료 목록, 검색과 화면 파일 경로.

계열 이름은 소스:코드 형식이다. 새 제공처는 series_lab.providers에 등록한다.
lab_catalog.json은 요청할 때마다 읽는다.
"""
from fastapi import APIRouter

from series_lab.catalog_api import router as catalog
from series_lab.dataset_api import router as dataset
from series_lab.files import router as files
from series_lab.observations_api import router as observations
from series_lab.search_api import router as search

router = APIRouter(prefix="/lab")
router.include_router(observations)
router.include_router(catalog)
router.include_router(search)
router.include_router(dataset)
router.include_router(files)
