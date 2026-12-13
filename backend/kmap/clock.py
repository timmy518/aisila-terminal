"""국내 지도 거래 시각."""
from datetime import datetime, timedelta, timezone

KST = timezone(timedelta(hours=9))


def _kr_open():
    """평일 서울 08~20시 (대체거래소 장전·장후 포함 — market._kr_hours 와 같은 범위)"""
    kst = datetime.now(KST)
    return kst.weekday() < 5 and 8 <= kst.hour < 20


def _today():
    return datetime.now(KST).strftime("%Y-%m-%d")


def _ms_day(ms):
    """체결 시각(ms) → 서울 날짜 'YYYY-MM-DD' (없으면 '')"""
    return datetime.fromtimestamp(ms / 1000, KST).strftime("%Y-%m-%d") if ms else ""
