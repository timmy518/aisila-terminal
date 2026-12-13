"""항공기 관측 자료 해석."""
from datetime import timezone

from weather_kr.clock import epoch
from weather_kr.tables import odd, table
from weather_kr.text import by_comma
from weather_kr.values import f, temp, turn

AMDAR_COLS = ["lon", "lat", "name", "ht", "ta", "ws", "wd", "to", "phase", "ts"]


def parse_amdar(text):
    """항공기 관측(AMDAR): TM(UTC), LON, LAT, HT(m), TA, WD, WS(노트), -, -, ST, RL, 출발, 도착"""
    rows = []
    for c in by_comma(text):
        if len(c) < 7: continue
        lon, lat = f(c[1], -181), f(c[2], -91)
        if lon is None or lat is None: continue
        wd, ws, ht = f(c[5]), f(c[6]), f(c[3], -1000)
        route = "→".join(x for x in (c[11] if len(c) > 11 else "", c[12] if len(c) > 12 else "") if x and x != "NULL")
        rows.append([lon, lat, f"{route or '항공기 관측'} {int(ht) if ht is not None else '?'}m", ht, temp(c[4]), None if ws is None else round(ws * 0.5144, 1), wd, turn(wd),
                     {"A": "상승", "D": "하강", "E": "수평 이동"}.get(c[9] if len(c) > 9 else "", c[9] if len(c) > 9 else ""), epoch(c[0], timezone.utc)])
    return table(AMDAR_COLS, rows[-4000:], note=odd(text, rows))
