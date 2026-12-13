"""Mount the quote relay and export the interface shared with the broker feed."""
from fastapi import APIRouter

from relay.availability import yahoo_down
from relay.diagnostics import router as diagnostics
from relay.quotes import router as quotes
from relay.state import LOCK, WANTED
from relay.supplement import inject

__all__ = ["LOCK", "WANTED", "inject", "router", "yahoo_down"]

router = APIRouter(prefix="/api/mkt")
router.include_router(quotes)
router.include_router(diagnostics)
