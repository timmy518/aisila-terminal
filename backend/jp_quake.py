"""일본 기상청 지진 발표. 실시간 강진 모니터 중계와 영상 분석은 제외한다."""
# KyoshinMonitorLib 색상식, MIT, Copyright (c) 2020 ingen084
from fastapi import APIRouter

from seismic.reports import layer_jma

router = APIRouter(prefix="/jp/quake")
LAYERS = {"jp_jma": layer_jma}

# from fastapi import APIRouter

# from seismic.monitor.clock import now_t
# from seismic.monitor.current_route import router as monitor_current_route
# from seismic.monitor.early import eew_at
# from seismic.monitor.early_layer import layer_eew
# from seismic.monitor.image_route import router as monitor_image_route
# from seismic.monitor.points_route import router as monitor_points_route
# from seismic.monitor.static_route import router as monitor_static_route
# from seismic.monitor.stations_layer import layer_shake
# from seismic.monitor.status_route import router as monitor_status_route
# from seismic.monitor.times import parse
# from seismic.reports import layer_jma

# router = APIRouter(prefix="/jp/quake")
# router.include_router(monitor_current_route)
# router.include_router(monitor_points_route)
# router.include_router(monitor_image_route)
# router.include_router(monitor_static_route)
# router.include_router(monitor_status_route)

# LAYERS = {"jp_shake": layer_shake, "jp_eew": layer_eew, "jp_jma": layer_jma}
