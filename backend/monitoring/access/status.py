"""관제 상태 확인 API."""
import os
import time

from fastapi import APIRouter

import its_quota
import kma as kma_hub
from monitoring.access.settings import KEYS
from monitoring.aviation.pacing import OPENSKY
from monitoring.cache import ERRORS, MEM
from monitoring.config import conf
from monitoring.datasets.storage import SETS, set_path
from monitoring.maritime.records import AIS
from monitoring.topics.archives import GD

router = APIRouter()

@router.get("/status")
def get_status():
    """출처별 상태: 열쇠가 들어갔는지, 받다가 난 오류, 받아 둔 정적 자료의 나이. 값 자체는 내보내지 않는다."""
    now = time.time()
    sets = {name: (f"{(now - os.path.getmtime(set_path(name))) / 86400:.1f}일 전" if os.path.exists(set_path(name)) else "없음") for name in SETS}
    return {"keys": {name: {"set": bool(conf(name)), "for": what} for name, what in KEYS.items()}, "errors": ERRORS, "sets": sets,
            "ships": {"stream": AIS["state"], "known": len(AIS["ships"]), "messages": AIS["count"]}, "conflict": {"events": len(GD["events"]), "files": len(GD["files"]), "newest": GD["last"]}, "cached": len(MEM), "opensky_left": OPENSKY["left"],
            "its": its_quota.status(),
            "kma": {k: v for k, v in kma_hub.usage().items() if k in ("day", "calls", "bytes", "lab_calls", "refused", "stopped", "last_error")}}
