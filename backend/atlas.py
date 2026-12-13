"""Mount map endpoints and bind the optional layer providers in priority order."""
from fastapi import APIRouter

import ioc_tide
import jp_quake
import jp_tsunami
import kma as kma_hub
import kr_tide
import quake_alerts
from monitoring.access.layers import router as access_layers
from monitoring.access.live import LIVE, router as access_live
from monitoring.access.settings import router as access_settings
from monitoring.access.static import router as access_static
from monitoring.access.status import router as access_status
from monitoring.access.tiles import router as access_tiles
from monitoring.cache import cached
from monitoring.cameras.routes import router as cameras_routes
from monitoring.config import conf
from monitoring.datasets.registry import register_datasets
from monitoring.datasets.routes import router as datasets_routes
from monitoring.traffic.usage import router as traffic_usage


router = APIRouter(prefix="/atlas")
register_datasets()

kma_hub.attach(conf=conf, cached=cached)
LIVE.update(kma_hub.LIVE)
router.include_router(kma_hub.router)
router.include_router(jp_quake.router)
LIVE.update(jp_quake.LAYERS)
router.include_router(jp_tsunami.router)
LIVE.update(jp_tsunami.LAYERS)
router.include_router(quake_alerts.router)
LIVE.update(quake_alerts.LAYERS)
LIVE.update(kr_tide.LAYERS)
LIVE.update(ioc_tide.LAYERS)
router.include_router(traffic_usage)
router.include_router(access_live)
router.include_router(access_settings)
router.include_router(datasets_routes)
router.include_router(access_layers)
router.include_router(access_status)
router.include_router(cameras_routes)
router.include_router(access_tiles)
router.include_router(access_static)
