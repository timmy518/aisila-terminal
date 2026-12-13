"""낙뢰 관측 자료 해석."""
from datetime import datetime

from weather_kr.clock import KST
from weather_kr.tables import table
from weather_kr.text import by_space
from weather_kr.values import f

LGT_COLS = ["lon", "lat", "name", "ka", "amp", "kind", "ts"]


def parse_lgt(text, limit=6000):
    """낙뢰: 번호 날짜 시각(+09:00) ns 좌표(WKB) 경도 위도 고도 세기(kA) 오차 종류(1 대지, 2 구름) …"""
    rows = []
    for t in by_space(text):
        if len(t) < 11: continue
        lon, lat, ka = f(t[5], -181), f(t[6], -91), f(t[8], -9000)
        if lon is None or lat is None: continue
        try: ts = int(datetime.strptime(t[1] + " " + t[2][:8], "%Y-%m-%d %H:%M:%S").replace(tzinfo=KST).timestamp())
        except ValueError: ts = 0
        kind = {"1": "대지 방전", "2": "구름 방전"}.get(t[10], t[10])
        rows.append([lon, lat, f"낙뢰 {ka if ka is not None else '?'}kA", ka, None if ka is None else abs(ka), kind, ts])
    return table(LGT_COLS, rows[-limit:], shown=len(rows), note="")
