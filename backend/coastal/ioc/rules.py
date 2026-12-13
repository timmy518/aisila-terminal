"""국제 조위 관측 범위와 시각."""
from datetime import datetime, timezone

BOX = (115.0, 15.0, 165.0, 55.0)  # 서·남·동·북
MAX_RATE, LIST_FRESH_H, LATE_S, GAP_FILL, EVERY_S = 2, 24, 1800, 6, 300  # 간격(분) 상한 · 목록에 남길 마지막 자료 나이 · '늦음' · 이어 채울 빈칸(분) · 받는 간격(초)

utcday = lambda: datetime.now(timezone.utc).strftime("%Y-%m-%d")
