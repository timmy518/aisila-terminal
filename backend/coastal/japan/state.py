"""일본 쓰나미 자료 상태."""
import threading

LOCK = threading.Lock()

CACHE = {"list": (0.0, None), "state": (0.0, None)}
DETAIL = {}  # 파일 이름 -> 상세 (발표 파일은 바뀌지 않는다)
