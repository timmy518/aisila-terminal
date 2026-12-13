"""현재 비행 경로 응답."""
import requests

from monitoring.aviation.auth import _token
from monitoring.http import BROWSER


def current_path(hexid):
    token = _token()
    res = requests.get("https://opensky-network.org/api/tracks/all", params={"icao24": hexid, "time": 0}, headers={**BROWSER, "Authorization": f"Bearer {token}"} if token else BROWSER, timeout=15)
    return [[round(p[2], 4), round(p[1], 4)] for p in (res.json().get("path") or []) if p[1] is not None and p[2] is not None][-600:] if res.status_code == 200 else []
