"""항구 목록과 좌표 형식."""
import re

from monitoring.http import fetch
from monitoring.records import table

def build_ports():
    def deg(text):
        m = re.match(r"(\d+)\D+(\d+)\D+(\d+)?\D*([NSEW])", text or "")
        return round((int(m.group(1)) + int(m.group(2)) / 60 + int(m.group(3) or 0) / 3600) * (-1 if m.group(4) in "SW" else 1), 4) if m else None
    rows = [[deg(p.get("longitude")), deg(p.get("latitude")), p.get("portName") or "", p.get("countryName") or "", p.get("harborSize") or ""] for p in fetch("https://msi.nga.mil/api/publications/world-port-index?output=json", timeout=120).json()["ports"]]
    return table(["lon", "lat", "name", "country", "size"], [r for r in rows if r[0] is not None and r[1] is not None])
