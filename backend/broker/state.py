"""토스 연결 상태와 잠금."""
import threading

SET_LOCK, TOKEN_LOCK = threading.Lock(), threading.Lock()
TOKEN = {"value": "", "until": 0.0, "issued": 0, "at": 0.0, "fail_at": 0.0, "fail": "", "revoked": 0}
STATE = {"error": "", "settings": (0.0, {})}
