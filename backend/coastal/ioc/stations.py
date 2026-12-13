"""국제 조위 관측소 목록 캐시."""
import json
import os
import time

from coastal.ioc.directory import DIR
from coastal.ioc.provider import get
from coastal.ioc.selection import select_stations
from coastal.ioc.state import STATE

def stations():
    """쓸 관측소 — 하루 한 번 목록을 받아 고른다. 파일에 남겨 재시작 뒤에도 쓰고, 받지 못하면 전 목록 그대로"""
    path = os.path.join(DIR, "stations.json")
    L = STATE["list"]
    if L is None:
        try:
            with open(path, encoding="utf-8") as f: L = json.load(f); STATE["list"] = L
        except (OSError, ValueError): L = None
    if L and time.time() - L.get("at", 0) < 86400: return L["items"]
    try: raw = get("/stations", {"showall": "all", "limit": 5000})
    except Exception: return (L or {}).get("items", [])
    items = select_stations(raw)
    if not items: return (L or {}).get("items", [])
    L = {"at": time.time(), "items": items}
    os.makedirs(DIR, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f: json.dump(L, f, ensure_ascii=False, indent=1)
    STATE["list"] = L
    return items
