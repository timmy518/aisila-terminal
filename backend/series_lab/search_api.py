"""랩 통합 검색 경로."""
from fastapi import APIRouter

from series_lab.dataset_search import dataset_rows
from series_lab.symbol_search import symbol_rows

router = APIRouter()

@router.get("/search")
def search(q: str = ""):
    """이름으로 자료 찾기: Yahoo(종목·지수·환율·선물)와 DBnomics(자료집). FRED는 열쇠 없이 검색할 수 없어 코드를 직접 넣는다."""
    q = q.strip()[:60]
    if len(q) < 2: return {"rows": []}
    rows = []
    rows.extend(symbol_rows(q))
    rows.extend(dataset_rows(q))
    return {"rows": rows}
