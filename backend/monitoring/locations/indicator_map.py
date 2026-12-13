"""세계은행 지표별 지도."""
from fastapi import HTTPException

from monitoring.cache import cached
from monitoring.http import fetch
from monitoring.locations.indicators import WB_IND

def live_wb(q):
    """지표 하나의 나라별 최근 값 (나라 색칠용). ind는 WB_IND에 있는 것만."""
    ind = q.get("ind", "")
    if ind not in {i[0] for i in WB_IND}: raise HTTPException(status_code=400, detail="없는 지표")
    def make():
        body = fetch(f"https://api.worldbank.org/v2/country/all/indicator/{ind}?format=json&mrnev=1&per_page=400", timeout=40).json()
        return {r["country"]["id"]: {"v": round(r["value"], 2), "y": r["date"]} for r in (body[1] or []) if r.get("value") is not None and len(r["country"]["id"]) == 2}
    return cached(f"wball:{ind}", 86400, make)
