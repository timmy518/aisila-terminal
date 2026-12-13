"""국제 부이 관측 자료 해석."""
from datetime import timezone

from weather_kr.clock import epoch
from weather_kr.observations.bounds import EAST_ASIA
from weather_kr.tables import odd, table
from weather_kr.text import by_space
from weather_kr.values import f, temp, turn

GBUOY_COLS = ["lon", "lat", "name", "tw", "ta", "ws", "wd", "to", "pa", "wh", "ts", "stn"]


def parse_gts_buoy(text, box=EAST_ASIA):
    """세계 부이 관측(GTS BUOY, 표류 부이 포함): TM STN LON LAT IW DU Q1 WD WS TA TD HM PA PS PT PR Q2 TW PW1 HW1 PW2 HW2"""
    last = {}
    for t in by_space(text):
        if len(t) < 18: continue
        lon, lat = f(t[2], -181), f(t[3], -91)
        if lon is None or lat is None or not (box[0] <= lon <= box[2] and box[1] <= lat <= box[3]): continue
        if t[1] in last and last[t[1]][0] >= t[0]: continue
        wd, wh = f(t[7]), (f(t[19]) if len(t) > 19 else None)
        last[t[1]] = (t[0], [lon, lat, "부이 " + t[1], temp(t[17]), temp(t[9]), f(t[8]), wd, turn(wd), f(t[12]), wh or None, epoch(t[0], timezone.utc), t[1]])
    rows = [v[1] for v in last.values()]
    return table(GBUOY_COLS, rows, note=odd(text, rows))
