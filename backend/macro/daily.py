"""진단 점수 자동 기록."""
from datetime import datetime, timezone

from macro.routes import get_macro

def _record_daily(stop):
    """화면을 보는 사람이 없는 날에도 진단 점수가 남게 한다. 미국 장이 끝난 뒤(UTC 21~22시대, 평일)에만 30분 간격으로 계산한다."""
    while not stop.wait(1800):
        utc = datetime.now(timezone.utc)
        if utc.weekday() < 5 and utc.hour in (21, 22):
            try: get_macro()
            except Exception as e: print(f"[market] 진단 점수 자동 기록 실패: {e}")
