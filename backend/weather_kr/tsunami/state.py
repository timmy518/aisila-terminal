"""기상청 지진해일 공유 상태."""
import threading

TSU = {"at": 0.0, "ok_at": 0.0, "busy": False, "recs": None, "said": "", "error": "", "msg_at": 0.0, "msg_for": 0, "msgs": [], "msg_error": "", "hold": None}
TSU_LOCK = threading.Lock()
