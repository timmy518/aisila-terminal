"""랩 탭(통계 분석 도구)의 서버 쪽: 과거 자료를 불러와 같은 모양으로 내보낸다. market.py가 이 라우터를 끼워 넣어 /api/mkt/lab/... 이 된다.

자료 하나의 이름은 "소스:코드"다. 예) yahoo:^KS11, fred:GS10, dbn:BIS/WS_CBPOL/M.KR, wb:KR/NY.GDP.MKTP.KD.ZG
새 소스를 추가하려면 src_○○(code) 함수를 만들어 SOURCES에 넣는다. 함수는 series(...)가 만든 dict를 돌려주면 된다.
자주 쓰는 자료의 목록은 lab_catalog.json에 있고 요청마다 다시 읽으므로, 목록에 항목을 더하는 것은 서버를 다시 켜지 않아도 된다."""
from series_lab.dataset_api import router as series_lab_dataset_api
from series_lab.search_api import router as series_lab_search_api
from series_lab.catalog_api import router as series_lab_catalog_api
from series_lab.observations_api import router as series_lab_observations_api
from ui.static import asset_response

from fastapi import APIRouter
from fastapi.responses import Response

router = APIRouter(prefix="/lab")

router.include_router(series_lab_observations_api)

router.include_router(series_lab_catalog_api)

router.include_router(series_lab_search_api)

router.include_router(series_lab_dataset_api)

@router.get("/file/{name}")
def lab_file(name: str):
    """랩 화면의 스크립트·스타일 파일. 요청마다 읽으므로 저장하면 바로 반영된다."""
    return asset_response(name)
