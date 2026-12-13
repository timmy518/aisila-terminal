"""국내외 지진 조회 상태."""
import threading

LOCK = threading.Lock()
C = {"kma": (0.0, None, "")}
