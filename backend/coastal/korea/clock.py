"""국내 조위 자료 날짜."""
from datetime import datetime, timedelta, timezone

KST = timezone(timedelta(hours=9))  # 관측 시각·날짜는 한국 시각 (컨테이너 시계가 UTC여도)
kday = lambda back=0: (datetime.now(KST) - timedelta(days=back)).strftime("%Y%m%d")
