"""중계용 뉴욕 장중 판정."""
import calendar
import time

def ny_regular(ts=None):
    """미국 정규장(뉴욕 평일 9:30~16:00)인가. 서머타임은 3월 둘째 일요일 ~ 11월 첫째 일요일 (zoneinfo는 이 컨테이너에 시간대 자료가 없을 수 있어 직접 셈)"""
    t = time.gmtime(ts or time.time())
    def sunday(month, nth):
        first = calendar.weekday(t.tm_year, month, 1)  # 월=0 … 일=6
        return 1 + (6 - first) % 7 + 7 * (nth - 1)
    utc_day = (t.tm_mon, t.tm_mday, t.tm_hour)
    dst = (3, sunday(3, 2), 7) <= utc_day < (11, sunday(11, 1), 6)  # 뉴욕 새벽 2시 = UTC 7시(겨울)·6시(여름)
    local = time.gmtime((ts or time.time()) - (4 if dst else 5) * 3600)
    m = local.tm_hour * 60 + local.tm_min
    return local.tm_wday < 5 and 570 <= m < 960
