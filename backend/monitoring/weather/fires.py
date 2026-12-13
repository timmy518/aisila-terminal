"""위성 화재 관측 집계."""
import csv
import io

from monitoring.cache import cached
from monitoring.http import fetch
from monitoring.records import num, table

def live_fires(q):
    """지난 24시간의 불 탐지 (NASA FIRMS, 위성 VIIRS). 0.1도 칸으로 모아 칸마다 가장 센 값과 탐지 수를 낸다."""
    def make():
        cells = {}
        for r in csv.DictReader(io.StringIO(fetch("https://firms.modaps.eosdis.nasa.gov/data/active_fire/noaa-20-viirs-c2/csv/J1_VIIRS_C2_Global_24h.csv", timeout=90).text)):
            if r.get("confidence") == "l": continue
            key, frp = (round(float(r["longitude"]), 1), round(float(r["latitude"]), 1)), num(r.get("frp"), 0)
            hit = cells.get(key)
            if hit: hit[0], hit[1] = max(hit[0], frp), hit[1] + 1
            else: cells[key] = [frp, 1]
        return table(["lon", "lat", "frp", "n"], [[k[0], k[1], round(v[0], 1), v[1]] for k, v in cells.items()])
    return cached("fires", 3600, make)
