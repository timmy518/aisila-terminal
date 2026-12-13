"""MarketData 옵션 재조회 거래일."""
import re
from datetime import datetime

from options.trading_days import _us_step


def retry_day(status, body, msg, session, asked):
    if status == 402 and "latest available is" in msg:  # 아직 안 열린 날 — 그쪽이 알려 준 가장 새 날로 (오류 응답은 크레딧을 안 쓴다)
        m = re.search(r"latest available is (\d{4})-(\d{2})-(\d{2})", msg)
        day = datetime(int(m.group(1)), int(m.group(2)), int(m.group(3))).date() if m else None
        if day and day not in asked: return day
    if body.get("s") == "no_data" and "closed" in msg.lower():  # 미리 셀 수 없는 휴장일 — 하루 더 물러난다
        return _us_step(session, -1)
    return None
