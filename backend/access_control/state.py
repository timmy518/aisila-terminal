"""로그인·메일 요청 상태."""
import threading

LOCK = threading.Lock()
FAILS, MAILS, TESTS, RESET = {}, [], [], {}  # 틀린 로그인: 주소 -> [시각…] · 보낸 확인 메일의 시각들 · 보낸 시험 메일의 시각들 · 지금 살아 있는 재설정 코드
