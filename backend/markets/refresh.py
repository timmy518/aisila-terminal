"""미국 지도 갱신 주기."""
from datetime import datetime, timezone

def map_ttl():
    """지도 갱신 주기(초). 일봉 기준이라 미국 정규장이 열린 동안에만 자주 돈다."""
    utc = datetime.now(timezone.utc)
    in_session = utc.weekday() < 5 and 13 * 60 <= utc.hour * 60 + utc.minute <= 21 * 60 + 30  # 서머타임과 무관하게 정규장을 덮는 범위
    return 120 if in_session else 1800
