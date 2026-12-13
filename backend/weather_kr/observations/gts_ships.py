"""국제 선박 관측 자료 해석."""
from datetime import timezone

from weather_kr.clock import epoch
from weather_kr.observations.bounds import EAST_ASIA
from weather_kr.tables import odd, table
from weather_kr.text import by_space
from weather_kr.values import f, temp, turn

GSHIP_COLS = ["lon", "lat", "name", "ta", "td", "hm", "ws", "wd", "to", "ps", "tw", "ts"]


def parse_gts_ship(text, box=EAST_ASIA):
    """세계 선박 관측(GTS SHIP): TM 이름 LAT LON … 10 WD 11 WS 12 TA 13 TD 14 HM 15 PA 16 PS … 30 TW. 범위 안의 것만, 배마다 가장 새 줄만"""
    last = {}
    for t in by_space(text):
        if len(t) < 31: continue
        lat, lon = f(t[2], -91), f(t[3], -181)
        if lon is None or lat is None or not (box[0] <= lon <= box[2] and box[1] <= lat <= box[3]): continue
        key = t[1] if t[1].upper() != "SHIP" else f"{t[1]}{lon}{lat}"
        if key in last and last[key][0] >= t[0]: continue
        wd = f(t[10])
        last[key] = (t[0], [lon, lat, t[1], temp(t[12]), temp(t[13]), f(t[14]), f(t[11]), wd, turn(wd), f(t[16]), temp(t[30]), epoch(t[0], timezone.utc)])
    rows = [v[1] for v in last.values()]
    return table(GSHIP_COLS, rows, note=odd(text, rows))
