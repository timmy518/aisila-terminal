"""FINRA 일별 파일 캐시."""
import threading
import time

import requests

from markets.http import SESSION

FINRA_DAYS, FINRA_LOCK = {}, threading.Lock()  # 'YYYYMMDD' -> 그날 파일 내용 (없으면 None과 확인 시각)


def _finra_text(day):
    """FINRA가 매일 저녁 올리는 공매도 거래량 파일(전 종목). 지난 날짜 파일은 바뀌지 않으므로 기억해 둔다."""
    with FINRA_LOCK:
        hit = FINRA_DAYS.get(day)
        if hit and (hit[0] is not None or time.time() - hit[1] < 3600): return hit[0]
    try:
        res = SESSION.get(f"https://cdn.finra.org/equity/regsho/daily/CNMSshvol{day}.txt", timeout=20)
        text = res.text if res.status_code == 200 and res.text.startswith("Date|") else None
    except requests.RequestException:
        text = None
    with FINRA_LOCK:
        FINRA_DAYS[day] = (text, time.time())
        for old in sorted(FINRA_DAYS)[:-30]: FINRA_DAYS.pop(old, None)  # 30일치만 둔다
    return text
