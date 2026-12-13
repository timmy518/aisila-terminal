"""뉴욕 현지 시각과 서머타임 변환."""
import time
from datetime import datetime, timedelta, timezone

def _ny_dst(y, m, d):
    """뉴욕 서머타임인 날인가 (3월 둘째 일요일 ~ 11월 첫째 일요일, 그날 새벽 2시 뒤 기준) — 컨테이너에 시간대 자료가 없을 수 있어 직접 센다(yahoo_relay.ny_regular 와 같은 규칙)"""
    def sunday(month, nth): return 1 + (6 - datetime(y, month, 1).weekday()) % 7 + 7 * (nth - 1)
    return (3, sunday(3, 2)) <= (m, d) < (11, sunday(11, 1))


def _ny_now(ts=None):
    """뉴욕 벽시계 (시간대 없는 datetime). 서머타임이 바뀌는 새벽의 한두 시간은 근사 — 거래일 셈에는 상관없다"""
    t = datetime.fromtimestamp(time.time() if ts is None else ts, timezone.utc).replace(tzinfo=None)
    guess = t - timedelta(hours=5)
    return t - timedelta(hours=4) if _ny_dst(guess.year, guess.month, guess.day) else guess


def _ny_ts(day, sec):
    """뉴욕 그날 0시에서 sec 초 뒤의 유닉스 시각"""
    off = 4 if _ny_dst(day.year, day.month, day.day) else 5
    return datetime(day.year, day.month, day.day, tzinfo=timezone.utc).timestamp() + sec + off * 3600
