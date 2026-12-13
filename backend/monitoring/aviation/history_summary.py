"""항공 이력 구간별 요약."""
import time

from monitoring.aviation.airports import _near_airport
from monitoring.aviation.history_altitude import low


def summarize_intervals(joined):
    out, now = [], time.time()
    for leg in joined:
        air = [p for p in leg if p[3] != "ground"]
        if len(air) < 8 or leg[-1][0] - leg[0][0] < 300: continue
        step = max(1, len(leg) // 400)
        out.append({"from": _near_airport(leg[0][2], leg[0][1]) if low(leg[0]) else "", "to": _near_airport(leg[-1][2], leg[-1][1]) if low(leg[-1]) else "", "start": int(leg[0][0]), "end": int(leg[-1][0]),
                    "cs": next((p[5] for p in leg if p[5]), ""), "now": now - leg[-1][0] < 600 and leg[-1][3] != "ground", "path": [[round(p[2], 4), round(p[1], 4)] for p in leg[::step]] + [[round(leg[-1][2], 4), round(leg[-1][1], 4)]]})
    return sorted(out, key=lambda f: -f["start"])[:30]
