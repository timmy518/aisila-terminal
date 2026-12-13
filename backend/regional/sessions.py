"""주요 거래소 시간대·장중 판정."""
from datetime import datetime, timedelta, timezone

# 시장별 거래 시간: (현지 시각이 UTC보다 몇 시간 빠른가, [(여는 분, 닫는 분)…]). 점심 휴장이 있는 곳은 둘로 나눈다. 유럽은 서머타임이 있어 시차를 그때그때 셈한다
SESSIONS = {"jp": (9, [(540, 690), (750, 930)]), "cn": (8, [(570, 690), (780, 900)]), "hk": (8, [(570, 720), (780, 970)]), "eu": (None, [(540, 1055)]), "uk": (None, [(480, 995)])}


def eu_summer(now):
    """유럽 서머타임인가: 3월 마지막 일요일 01:00 UTC부터 10월 마지막 일요일 01:00 UTC까지"""
    def last_sunday(month):
        d = datetime(now.year, month, 31, 1, tzinfo=timezone.utc)
        return d - timedelta(days=(d.weekday() + 1) % 7)
    return last_sunday(3) <= now < last_sunday(10)


def local_time(market, at=None):
    """그 시장의 현지 시각 (at: 유닉스 초. 없으면 지금)"""
    now = datetime.fromtimestamp(at, timezone.utc) if at else datetime.now(timezone.utc)
    offset = SESSIONS[market][0]
    if offset is None: offset = (2 if eu_summer(now) else 1) - (1 if market == "uk" else 0)
    return now + timedelta(hours=offset)


def in_session(market):
    """지금 그 시장의 정규 거래 시간인가 (휴일은 모른다). fx: 외환은 월요일 아침부터 토요일 아침까지 쉬지 않는다"""
    if market == "fx":
        utc = datetime.now(timezone.utc)
        return not (utc.weekday() == 5 or (utc.weekday() == 6 and utc.hour < 21) or (utc.weekday() == 4 and utc.hour >= 21))
    t = local_time(market)
    return t.weekday() < 5 and any(a <= t.hour * 60 + t.minute < b for a, b in SESSIONS[market][1])
