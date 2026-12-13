"""교통정보 발생 시각."""
import re
from datetime import datetime, timedelta, timezone

KST = timezone(timedelta(hours=9))


def stamp(text):
    """'YYYYMMDDHHMMSS'(또는 앞 12자리) 한국 시각 → 초. 못 읽으면 0"""
    t = re.sub(r"\D", "", str(text or ""))
    for fmt, n in (("%Y%m%d%H%M%S", 14), ("%Y%m%d%H%M", 12), ("%Y%m%d", 8)):
        if len(t) >= n:
            try: return int(datetime.strptime(t[:n], fmt).replace(tzinfo=KST).timestamp())
            except ValueError: continue
    return 0
