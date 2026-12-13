"""국제 조위 자료의 분별 정리."""
from datetime import datetime, timezone


def minute_readings(rows):
    m = {}
    for r in rows if isinstance(rows, list) else []:
        v = r.get("slevel")
        if not isinstance(v, (int, float)) or v <= -900: continue
        try: t = int(datetime.strptime(str(r.get("stime"))[:16], "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc).timestamp() // 60)
        except ValueError: continue
        m[t] = v * 100.0
    return m
