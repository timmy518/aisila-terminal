"""발전소 목록 읽기."""
import csv
import io

from monitoring.http import fetch
from monitoring.records import num, table

def build_plants():
    text = fetch("https://raw.githubusercontent.com/wri/global-power-plant-database/master/output_database/global_power_plant_database.csv", timeout=120).content.decode("utf-8", "replace")
    rows = [[round(float(r["longitude"]), 3), round(float(r["latitude"]), 3), r["name"], r["primary_fuel"], round(num(r["capacity_mw"], 0)), r["country_long"]] for r in csv.DictReader(io.StringIO(text)) if r["latitude"]]
    return table(["lon", "lat", "name", "fuel", "mw", "country"], rows)
