"""Private endpoints under the existing terminal authentication guard."""
from fastapi import APIRouter
from fastapi.responses import JSONResponse

from public_sources.catalog import catalog

router = APIRouter(prefix="/api/mkt/osint", tags=["public sources"])


@router.get("/catalog")
def source_catalog():
    return JSONResponse(catalog(), headers={"Cache-Control": "private, no-cache"})
