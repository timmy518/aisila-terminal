"""랩 자료 목록 경로."""
from fastapi import APIRouter

from series_lab.catalog import catalog
from series_lab.providers import SOURCES

router = APIRouter()

@router.get("/catalog")
def get_catalog():
    return {**catalog(), "sources": list(SOURCES)}
