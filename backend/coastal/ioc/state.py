"""국제 조위 관측 자료 상태."""
import threading

LOCK = threading.Lock()
STATE = {"at": 0.0, "busy": False, "rows": {}, "error": "", "base_at": 0.0, "base": None, "list": None}
