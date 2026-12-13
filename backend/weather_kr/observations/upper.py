"""고층 기상 자료 해석."""
from datetime import timezone

from weather_kr.clock import epoch
from weather_kr.tables import odd, table
from weather_kr.text import by_space
from weather_kr.values import f, turn

LEVELS = (850, 700, 500, 300, 200, 100)
UPPER_COLS = ["lon", "lat", "name", "t850", "t700", "t500", "t300", "t200", "t100", "ws850", "ws500", "ws300", "ws200", "wd300", "to", "top", "ts", "stn"]


def parse_upper(text, upp):
    """고층(레윈존데): TM STN PA GH TA TD WD WS FLAG → 지점마다 표준 기압면(850~100hPa)의 기온·바람과 가장 높이 올라간 기압면"""
    by = {}
    for t in by_space(text):
        if len(t) < 8: continue
        pa = f(t[2])
        if pa is None: continue
        s = by.setdefault(t[1], {"tm": t[0], "top": pa, "lv": {}})
        s["top"] = min(s["top"], pa)
        lv = round(pa)
        if lv in LEVELS and abs(pa - lv) < 0.05: s["lv"][lv] = (f(t[4], -900), f(t[6]), f(t[7]))
    rows = []
    for stn, s in by.items():
        at = upp.get(stn) or upp.get(stn[-3:]) or upp.get(str(int(stn) % 1000) if stn.isdigit() else "")
        if not at: continue
        g = lambda lv, i: (s["lv"].get(lv) or (None, None, None))[i]
        rows.append([at[0], at[1], at[2]] + [g(lv, 0) for lv in LEVELS] + [g(850, 2), g(500, 2), g(300, 2), g(200, 2), g(300, 1), turn(g(300, 1)), s["top"], epoch(s["tm"], timezone.utc), stn])
    return table(UPPER_COLS, rows, note=odd(text, rows))
