"""세계 항공 정보 요약."""
from monitoring.aviation.auth import _token
from monitoring.aviation.pacing import _pace
from monitoring.aviation.source import _opensky
from monitoring.cache import cached
from monitoring.records import table

# ================================================================ 항공
AC_COLS = ["lon", "lat", "track", "alt", "gs", "cs", "hex", "type", "reg", "mil", "squawk", "ground", "sanc", "age"]  # age: 그 위치가 몇 초 전의 것인지


def live_world(q):
    """전 세계 항공기 한 장 (OpenSky). 열쇠가 없으면 하루 100번 한도라 15분에 한 번, 있으면 30초부터."""
    token = _token()
    ttl = _pace(30, token)
    def make():
        rows, ts = _opensky()
        return table(AC_COLS, rows, source="OpenSky", ts=ts, every=ttl, world=1)
    return {**cached("world", ttl, make), "limit": 30 if token else 12}
