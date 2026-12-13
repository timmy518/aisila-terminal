"""관제 뉴스 지도."""
from monitoring.cache import cached
from monitoring.locations.gazetteer import gazetteer
from monitoring.locations.match import locate
from monitoring.records import table
from monitoring.topics.local import news_items

def live_news(q):
    def make():
        geo, rows = gazetteer(), []
        for i in news_items():
            for at in locate(i.get("title") or "", i.get("lang") or "en", geo):
                rows.append([at[0], at[1], i["title"], i.get("cat") or "", int(i.get("ts") or 0), i.get("link") or "", at[2], i.get("src") or "", i.get("lang") or ""])
        return table(["lon", "lat", "name", "kind", "ts", "link", "place", "src", "lang"], rows)
    return cached("news", 60, make)
