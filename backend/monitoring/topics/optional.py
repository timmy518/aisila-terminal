"""추가 통계 자료 설정."""
from monitoring.cache import cached
from monitoring.config import conf
from monitoring.http import BROWSER, fetch
from monitoring.records import stamp, table

def live_ucdp(q):
    """분쟁 사건 (UCDP 후보 사건). 무료 토큰(ucdp_token)이 있어야 한다."""
    token = conf("ucdp_token")
    if not token: return table(["lon", "lat", "name", "kind", "ts", "link", "deaths", "country"], [], need="ucdp_token")
    def make():
        body = fetch("https://ucdpapi.pcr.uu.se/api/gedevents/25.0.9?pagesize=1000", timeout=60, headers={**BROWSER, "x-ucdp-access-token": token}).json()
        rows = [[e["longitude"], e["latitude"], e.get("dyad_name") or e.get("conflict_name") or "", "분쟁", stamp((e.get("date_start") or "")[:10], "%Y-%m-%d"), (e.get("source_article") or "")[:200], e.get("best") or 0, e.get("country") or ""]
                for e in body.get("Result") or [] if e.get("latitude") is not None]
        return table(["lon", "lat", "name", "kind", "ts", "link", "deaths", "country"], rows)
    return cached("ucdp", 6 * 3600, make)
