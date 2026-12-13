"""기상청 지진해일 발표 시각."""
import re
import time
from datetime import datetime

from weather_kr.clock import KST
from weather_kr.tsunami.policy import TSU_WINDOW_S

def tsu_epoch(text):
    """'2024-01-01 16:35:31' · '202401011635' 같은 한국 시각 → 초 (못 읽으면 0)"""
    d = re.sub(r"\D", "", str(text or ""))
    for n, pattern in ((14, "%Y%m%d%H%M%S"), (12, "%Y%m%d%H%M")):
        if len(d) >= n:
            try: return int(datetime.strptime(d[:n], pattern).replace(tzinfo=KST).timestamp())
            except ValueError: continue
    return 0


def tsu_current(r, now=None):
    """이 발표를 '지금 발표'로 보는가: 발표 뒤 24시간 안 (시계가 조금 어긋난 것은 10분까지 봐준다)"""
    if not r or not r.get("issued"): return False
    return -600 <= (now or time.time()) - r["issued"] <= TSU_WINDOW_S


def tsu_when(ts, now=None):
    """발표 시각 글 (한국 시각) — 오늘이면 'HH:MM', 올해면 'MM-DD HH:MM', 그보다 앞이면 'YYYY-MM-DD HH:MM'"""
    if not ts: return ""
    t, n = datetime.fromtimestamp(ts, KST), datetime.fromtimestamp(now or time.time(), KST)
    return t.strftime("%H:%M" if t.date() == n.date() else "%m-%d %H:%M" if t.year == n.year else "%Y-%m-%d %H:%M")
