"""Private endpoints under the existing terminal authentication guard."""
from fastapi import APIRouter, Request

from public_sources.boundary import action, result
from public_sources import service
from fastapi.responses import JSONResponse

from public_sources.catalog import catalog

router = APIRouter(prefix="/api/mkt/osint", tags=["public sources"])


@router.get("/catalog")
def source_catalog():
    return JSONResponse(catalog(), headers={"Cache-Control": "private, no-cache"})


@router.get("/services")
def source_services():
    return result(service.describe())


@router.post("/lookup")
async def source_lookup(request: Request):
    return await action(request, service.lookup, ("service", "query"))
