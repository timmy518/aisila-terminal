"""여행 공지 국가 연결."""
import re
from xml.etree import ElementTree as ET

from monitoring.cache import cached
from monitoring.datasets.storage import read_set
from monitoring.http import fetch

def live_advisories(q):
    """미국 국무부 여행경보 (나라별 1~4단계). 나라 색칠과 나라 상세에 쓴다."""
    def make():
        rows = read_set("countries")["rows"]
        land, by_iso = {r[3].lower(): r for r in rows}, {r[0]: r for r in rows}
        alias = {"burma (myanmar)": "MM", "the bahamas": "BS", "the gambia": "GM", "turkey": "TR", "türkiye": "TR", "cote d ivoire": "CI", "côte d'ivoire": "CI", "mainland china, hong kong & macau": "CN", "china": "CN",
                 "the kyrgyz republic": "KG", "kyrgyz republic": "KG", "south korea": "KR", "north korea": "KP", "russia": "RU", "democratic republic of the congo": "CD", "republic of the congo": "CG", "united states": "US",
                 "czechia": "CZ", "eswatini": "SZ", "timor-leste": "TL", "the netherlands": "NL", "macau": "MO", "hong kong": "HK", "taiwan": "TW", "vietnam": "VN", "laos": "LA", "syria": "SY", "iran": "IR", "tanzania": "TZ",
                 "bolivia": "BO", "venezuela": "VE", "moldova": "MD", "brunei": "BN", "cabo verde": "CV", "sao tome and principe": "ST", "israel, the west bank and gaza": "IL", "micronesia": "FM"}
        out = {}
        for item in ET.fromstring(fetch("https://travel.state.gov/_res/rss/TAsTWs.xml", timeout=60).content).iter("item"):
            m = re.match(r"\s*(.+?)\s+-\s+Level (\d)", item.findtext("title") or "")
            if not m: continue
            name = m.group(1).replace(" Travel Advisory", "").strip().lower()
            c = land.get(name) or by_iso.get(alias.get(name, "")) or (next((r for key, r in land.items() if key in name or name in key), None) if len(name) >= 6 else None)
            if c: out[c[0]] = {"level": int(m.group(2)), "link": item.findtext("link") or "", "date": item.findtext("pubDate") or "", "name": c[2]}
        return out
    return cached("advisories", 6 * 3600, make)
