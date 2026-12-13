"""도로 돌발 시각의 한국 시간 변환."""
from datetime import datetime, timedelta, timezone


def incident_stamp(text):
    try: return datetime.strptime(str(text)[:14], "%Y%m%d%H%M%S").replace(tzinfo=timezone(timedelta(hours=9))).timestamp()
    except ValueError: return 0
