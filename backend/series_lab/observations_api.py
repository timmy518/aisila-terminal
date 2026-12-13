"""랩 시계열 경로."""
from fastapi import APIRouter

from series_lab.cache import load_series
from series_lab.catalog import catalog

router = APIRouter()

@router.get("/series")
def get_series(key: str):
    data = load_series(key.strip())
    names = {i["key"]: i for g in catalog().get("groups", []) for i in g.get("items", [])}
    hit = names.get(data["key"])
    return {**data, "name": hit["name"], "unit": hit.get("unit") or data["unit"]} if hit else data  # 목록에 있는 자료는 목록의 한글 이름으로
