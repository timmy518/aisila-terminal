"""기상청 사용량 계수기."""
import threading
from collections import deque

USE = {"day": "", "calls": 0, "bytes": 0, "lab_calls": 0, "lab_bytes": 0, "by": {}, "refused": 0, "last_error": ""}
USE_LOCK, RECENT, RECENT_LAB, SAVED = threading.Lock(), deque(), deque(), {"at": 0.0}
