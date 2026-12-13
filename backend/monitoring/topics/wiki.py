"""국가별 위키백과 화제."""
import re
from datetime import datetime, timedelta, timezone

from monitoring.cache import cached
from monitoring.http import POLITE, fetch

def wiki_top(geo):
    def make():
        day = datetime.now(timezone.utc) - timedelta(days=2)
        body = fetch(f"https://wikimedia.org/api/rest_v1/metrics/pageviews/top-per-country/{geo}/all-access/{day:%Y/%m/%d}", headers=POLITE).json()
        skip = re.compile(r"^(Main_Page|Special:|위키백과:|특수:|Wikipedia:|Portal:|파일:|File:|メインページ|Hauptseite)")
        return [{"title": a["article"].replace("_", " "), "project": a.get("project", ""), "views": a.get("views_ceil") or 0} for a in body["items"][0]["articles"] if not skip.match(a["article"])][:15]
    return cached(f"wiki:{geo}", 6 * 3600, make)
