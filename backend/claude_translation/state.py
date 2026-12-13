"""번역 사용량 상태."""
import threading

LOCK = threading.Lock()
U = {"month": "", "usd": 0.0, "models": {}, "retries": 0, "to_next": 0, "refusals": 0, "num_haiku": 0, "num_sonnet": 0, "num_left": 0, "batch_redo": 0,
     "sonnet_lang": 0, "sonnet_failed": 0, "last_error": "", "loaded": False}  # sonnet_lang: 허용 밖 언어라 Sonnet 으로 보낸 제목 · sonnet_failed: Sonnet 도 검사·거절로 못 해 다음 엔진으로 (12-03)
COUNTERS = ("month", "usd", "models", "retries", "to_next", "refusals", "num_haiku", "num_sonnet", "num_left", "batch_redo", "sonnet_lang", "sonnet_failed")
