"""국제 재난 알림 자료."""
from xml.etree import ElementTree as ET

from monitoring.cache import cached
from monitoring.http import fetch
from monitoring.records import num, rfc_time, table

GDACS_KO = {"EQ": "지진", "TC": "열대 저기압", "FL": "홍수", "VO": "화산", "DR": "가뭄", "WF": "산불"}


def live_gdacs(q):
    def make():
        ns = {"geo": "http://www.w3.org/2003/01/geo/wgs84_pos#", "gdacs": "http://www.gdacs.org"}
        rows = []
        for item in ET.fromstring(fetch("https://www.gdacs.org/xml/rss.xml", timeout=60).content).iter("item"):
            lat, lon = num(item.findtext("geo:Point/geo:lat", None, ns)), num(item.findtext("geo:Point/geo:long", None, ns))
            if lat is None or lon is None: continue
            kind = item.findtext("gdacs:eventtype", "", ns)
            rows.append([round(lon, 3), round(lat, 3), item.findtext("title") or "", GDACS_KO.get(kind, kind), rfc_time(item.findtext("pubDate") or ""), item.findtext("link") or "",
                         item.findtext("gdacs:alertlevel", "", ns), item.findtext("gdacs:country", "", ns)])
        return table(["lon", "lat", "name", "kind", "ts", "link", "level", "country"], rows)
    return cached("gdacs", 900, make)
