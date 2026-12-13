"""관제 레이어 목록 API."""
import json
import os

from fastapi import APIRouter

from monitoring.access.settings import KEYS
from monitoring.config import conf
from monitoring.paths import ASSET_DIR

router = APIRouter()

@router.get("/layers")
def get_layers():
    with open(os.path.join(ASSET_DIR, "atlas_layers.json"), "r", encoding="utf-8") as f: body = json.load(f)
    return {**body, "keys": {name: bool(conf(name)) for name in KEYS}, "key_for": KEYS}
