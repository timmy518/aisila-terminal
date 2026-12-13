"""교통정보 호출 상태."""
import threading

from traffic_kr.limits import DEFAULT_LIMIT

LOCK = threading.Lock()
USE = {"month": "", "calls": 0, "by": {}, "days": {}, "api": {}, "api_h": {}, "refused_until": 0.0, "refused_at": "", "refused_api": {}, "stopped": {}}
SAVED, LIMIT, SEED = {"at": 0.0}, {"at": 0.0, "value": DEFAULT_LIMIT}, {"at": 0.0, "value": {}}
