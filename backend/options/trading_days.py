"""미국 휴장일과 거래일 이동."""
from datetime import datetime, timedelta

_US_HOLI = {}


def _easter(y):
    """그레고리력 부활절 (익명 알고리즘) — 성금요일 휴장을 셀 때"""
    a, b, c = y % 19, y // 100, y % 100
    d, e, f = b // 4, b % 4, (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    n = h + l - 7 * m + 114
    return datetime(y, n // 31, n % 31 + 1).date()


def _us_holidays(year):
    """뉴욕증권거래소 휴장일을 규칙으로 센다 (조기 마감일은 거래일). 그때그때 정하는 휴장(국장 등)은 MarketData 가 'Market closed' 로 답하면 하루 더 물러나 묻는다"""
    if year in _US_HOLI: return _US_HOLI[year]

    def nth(month, wd, n):  # 그달 n번째 그 요일(월=0) · n=-1 은 마지막
        if n > 0:
            first = datetime(year, month, 1)
            return (first + timedelta(days=(wd - first.weekday()) % 7 + 7 * (n - 1))).date()
        last = datetime(year + (month == 12), month % 12 + 1, 1) - timedelta(days=1)
        return (last - timedelta(days=(last.weekday() - wd) % 7)).date()

    def fixed(month, day, sat=True):  # 토요일이면 금요일에 쉼(sat=False 면 안 쉼 — 새해 첫날) · 일요일이면 월요일에 쉼
        x = datetime(year, month, day).date()
        if x.weekday() == 5: return x - timedelta(days=1) if sat else None
        return x + timedelta(days=1) if x.weekday() == 6 else x
    days = {fixed(1, 1, sat=False), nth(1, 0, 3), nth(2, 0, 3), _easter(year) - timedelta(days=2), nth(5, 0, -1),
            fixed(6, 19), fixed(7, 4), nth(9, 0, 1), nth(11, 3, 4), fixed(12, 25)}
    days.discard(None)
    _US_HOLI[year] = days
    return days


def _us_open(day): return day.weekday() < 5 and day not in _us_holidays(day.year)


def _us_step(day, step):
    """day 의 앞(step=-1)·뒤(+1) 거래일"""
    day += timedelta(days=step)
    while not _us_open(day): day += timedelta(days=step)
    return day
