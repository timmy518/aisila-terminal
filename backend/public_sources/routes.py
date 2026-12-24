"""Private endpoints under the existing terminal authentication guard."""
from fastapi import APIRouter, Request

from public_sources.boundary import action, result
from public_sources import archive, service, subscriptions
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


@router.post("/collections")
async def source_collections(request: Request):
    return await action(request, archive.index, ())


@router.post("/archive")
async def source_archive(request: Request):
    return await action(request, archive.load, ("service", "query"))


@router.post("/remove")
async def source_remove(request: Request):
    return await action(request, archive.remove, ("service", "query", "confirm"))


@router.post("/plans")
async def source_plans(request: Request):
    return await action(request, subscriptions.plans, ())


@router.post("/schedule")
async def source_schedule(request: Request):
    return await action(request, subscriptions.configure, ("service", "query", "hours"))


@router.post("/contract")
async def source_contract(request: Request):
    return await action(request, service.contract, ("service", "query", "confirm"))
