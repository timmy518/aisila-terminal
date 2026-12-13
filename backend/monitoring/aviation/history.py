"""항공 일별 자료 해석."""
from datetime import datetime, timedelta, timezone

import requests

from monitoring.http import BROWSER

def _trace_day(hexid, back):
    """adsb.lol이 공개하는 기체별 하루치 항적 (ODbL 공개 자료). back 0은 지금까지의 최근 하루, 1 이상은 그만큼 전날(UTC)."""
    day = datetime.now(timezone.utc) - timedelta(days=back)
    url = f"https://globe.adsb.lol/data/traces/{hexid[-2:]}/trace_full_{hexid}.json" if back == 0 else f"https://globe.adsb.lol/globe_history/{day:%Y/%m/%d}/traces/{hexid[-2:]}/trace_full_{hexid}.json"
    try: res = requests.get(url, headers={**BROWSER, "Referer": "https://globe.adsb.lol/"}, timeout=25)
    except Exception: return []
    if res.status_code != 200: return []
    body = res.json()
    base = body.get("timestamp") or 0
    return [(base + p[0], p[1], p[2], p[3], p[6] if len(p) > 6 and isinstance(p[6], int) else 0, ((p[8] or {}).get("flight") or "").strip() if len(p) > 8 and isinstance(p[8], dict) else "") for p in body.get("trace") or [] if p[1] is not None]
