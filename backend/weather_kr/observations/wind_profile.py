"""연직 바람 자료 해석."""
from datetime import timezone

from weather_kr.clock import epoch
from weather_kr.tables import odd, table
from weather_kr.text import by_space
from weather_kr.values import f, turn

HEIGHTS = (500, 1500, 3000, 5000)
WPF_COLS = ["lon", "lat", "name", "ws05", "wd05", "ws15", "wd15", "ws30", "wd30", "ws50", "wd50", "to", "ts", "stn"]


def parse_wpf(text, wpf):
    """연직바람관측(윈드프로파일러): TM STN HT WD WS U V W QC → 지점마다 0.5·1.5·3·5km에 가장 가까운 높이의 바람"""
    by = {}
    for t in by_space(text):
        if len(t) < 5: continue
        ht, wd, ws = f(t[2]), f(t[3]), f(t[4])
        if ht is None or ws is None or wd is None: continue
        s = by.setdefault(t[1], {"tm": t[0], "best": {}})
        for h in HEIGHTS:
            gap = abs(ht - h)
            if gap <= 300 and (h not in s["best"] or gap < s["best"][h][0]): s["best"][h] = (gap, round(ws, 1), round(wd))
    rows = []
    for stn, s in by.items():
        at = wpf.get(stn)
        if not at: continue
        vals = []
        for h in HEIGHTS: vals += list((s["best"].get(h) or (0, None, None))[1:])
        rows.append([at[0], at[1], at[2]] + vals + [turn(vals[3]), epoch(s["tm"], timezone.utc), stn])
    return table(WPF_COLS, rows, note=odd(text, rows))
