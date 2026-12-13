"""시세 갱신 시간대."""
from datetime import datetime, timedelta, timezone

KST = timezone(timedelta(hours=9))


def _us_regular():  # 뉴욕 정규장(09:30~16:00)을 서머타임과 무관하게 덮는 범위
    utc = datetime.now(timezone.utc)
    return utc.weekday() < 5 and 13 * 60 + 30 <= utc.hour * 60 + utc.minute <= 21 * 60


def _us_hours():  # 뉴욕 04~20시(프리마켓~애프터마켓)를 서머타임과 무관하게 덮는 범위
    utc = datetime.now(timezone.utc)
    m = utc.hour * 60 + utc.minute
    return (utc.weekday() < 5 and m >= 8 * 60) or (0 < utc.weekday() < 6 and m <= 60)


def _kr_hours():  # 서울 08~20시 (대체거래소의 장전·장후 시간 포함)
    kst = datetime.now(timezone.utc) + timedelta(hours=9)
    return kst.weekday() < 5 and 8 <= kst.hour < 20
