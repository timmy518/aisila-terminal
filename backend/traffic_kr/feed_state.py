"""교통정보 응답과 오류 기록."""
import threading

MEM, LOCKS, GUARD = {}, {}, threading.Lock()
ERRORS = {}  # API별 마지막 오류 (상태 화면용 — 열쇠·주소가 없는 글)
