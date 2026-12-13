"""유럽 통계청 시계열."""
from regional.http import get

def eurostat(code, query):
    d = get(f"https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{code}?format=JSON&lang=EN&{query}", timeout=20).json()
    index = d["dimension"]["time"]["category"]["index"]
    if isinstance(index, dict):
        times = {int(position): label for label, position in index.items()}
    else:
        times = index
    return sorted((times[int(i)], float(v)) for i, v in (d.get("value") or {}).items())
