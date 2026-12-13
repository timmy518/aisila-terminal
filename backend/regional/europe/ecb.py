"""유럽중앙은행 자료."""
import csv
import io

from regional.http import get

def ecb(key, n):
    """유럽중앙은행 자료 창구 (열쇠 없이 열려 있다): {계열 이름: [(시점, 값)…]}"""
    out = {}
    for r in csv.DictReader(io.StringIO(get(f"https://data-api.ecb.europa.eu/service/data/{key}?lastNObservations={n}&format=csvdata", timeout=20).text)):
        try: out.setdefault(r["KEY"], []).append((r["TIME_PERIOD"], float(r["OBS_VALUE"])))
        except (KeyError, ValueError): pass
    if not out: raise RuntimeError("유럽중앙은행: 자료 없음")
    return out
