"""공항 목록 읽기."""
import csv
import io

from monitoring.http import fetch
from monitoring.records import table

def build_airports():
    text = fetch("https://davidmegginson.github.io/ourairports-data/airports.csv", timeout=120).content.decode("utf-8", "replace")
    rows = [[round(float(r["longitude_deg"]), 4), round(float(r["latitude_deg"]), 4), r["name"], r["iata_code"], r["gps_code"] or r["ident"], "L" if r["type"] == "large_airport" else "M", r["iso_country"], r["municipality"]]
            for r in csv.DictReader(io.StringIO(text)) if r["type"] in ("large_airport", "medium_airport") and r["latitude_deg"]]
    return table(["lon", "lat", "name", "iata", "icao", "size", "iso", "city"], rows)
