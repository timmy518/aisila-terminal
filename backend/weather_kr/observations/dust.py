"""황사 관측 자료 해석."""
from weather_kr.clock import epoch
from weather_kr.stations_text import place
from weather_kr.tables import odd, table
from weather_kr.text import by_comma
from weather_kr.values import f

PM_COLS = ["lon", "lat", "name", "pm10", "ts", "stn"]


def parse_pm10(text, *names):
    """황사(PM10) 관측: TM, STN, PM10, FLAG, MQC. 지점마다 가장 새 값. 좌표는 지상 관측 지점 표에서 (황사 지점 표는 따로 활용신청이 필요하다)"""
    last, miss = {}, 0
    for c in by_comma(text):
        if len(c) < 3: continue
        v = f(c[2])
        if v is None or (c[1] in last and last[c[1]][0] >= c[0]): continue
        last[c[1]] = (c[0], v)
    rows = []
    for stn, (tm, v) in last.items():
        at = place(stn, *names)
        if not at: miss += 1; continue
        rows.append([at[0], at[1], at[2], v, epoch(tm), stn])
    return table(PM_COLS, rows, miss=miss or None, note=odd(text, rows))
