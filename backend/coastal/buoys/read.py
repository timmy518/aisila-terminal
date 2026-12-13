"""심해 부표 자료 수신."""
from datetime import datetime, timezone

from coastal.japan.client import HTTP

DART_URL = "https://www.ndbc.noaa.gov/data/realtime2/{}.dart"


def dart_one(sid):
    res = HTTP.get(DART_URL.format(sid), headers={"Range": "bytes=0-8191"}, timeout=20)
    if res.status_code not in (200, 206): raise RuntimeError(f"HTTP {res.status_code}")
    rows = []
    for line in res.text.splitlines():
        t = line.split()
        if len(t) < 8 or t[0].startswith("#"): continue
        try: rows.append((int(datetime(int(t[0]), int(t[1]), int(t[2]), int(t[3]), int(t[4]), int(t[5]), tzinfo=timezone.utc).timestamp()), int(t[6]), float(t[7])))  # 파일 시각은 UTC
        except ValueError: continue  # 잘린 마지막 줄 등
    return sorted(rows)
