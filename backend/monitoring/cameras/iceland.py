"""아이슬란드 교통 카메라 목록."""
from monitoring.http import fetch


def iceland(rows):
    for c in fetch("https://gagnaveita.vegagerdin.is/api/vefmyndavelar2014_1", timeout=60).json():
        if c.get("Breidd") and c.get("Slod"): rows.append([round(c["Lengd"], 4), round(c["Breidd"], 4), c.get("Skyring") or c.get("Myndavel") or "", "img", c["Slod"], "아이슬란드 도로청", "IS"])
