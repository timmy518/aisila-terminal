"""위성 궤도 자료 캐시."""
import json
import os
import time

from fastapi import HTTPException

from monitoring.cache import ERRORS, cached
from monitoring.http import fetch
from monitoring.paths import SET_DIR

# ================================================================ 위성
SAT_GROUPS = {"stations", "visual", "gps-ops", "galileo", "beidou", "glo-ops", "weather", "resource", "military", "starlink", "oneweb", "geo", "science"}


def live_sats(q):
    """위성 궤도 요소 (CelesTrak). 묶음마다 3시간에 한 번만 받고 파일로도 남겨, 서버를 다시 켜거나 CelesTrak이 막혀도 받아 둔 것으로 그린다 (궤도 요소는 며칠은 쓸 만하다)."""
    group = q.get("group", "stations")
    if group not in SAT_GROUPS: raise HTTPException(status_code=400, detail="없는 위성 묶음")
    path = os.path.join(SET_DIR, f"tle_{group}.json")
    def saved():
        with open(path, "r", encoding="utf-8") as f: return json.load(f)
    def make():
        age = time.time() - os.path.getmtime(path) if os.path.exists(path) else None
        if age is not None and age < 3 * 3600: return saved()
        try:
            lines = [line.rstrip() for line in fetch(f"https://celestrak.org/NORAD/elements/gp.php?GROUP={group}&FORMAT=tle", timeout=30).text.splitlines() if line.strip()]
            data = {"group": group, "ts": int(time.time()), "tle": [[lines[i].strip(), lines[i + 1], lines[i + 2]] for i in range(0, len(lines) - 2, 3) if lines[i + 1].startswith("1 ") and lines[i + 2].startswith("2 ")]}
            if not data["tle"]: raise RuntimeError("빈 응답")
            os.makedirs(SET_DIR, exist_ok=True)
            with open(path + ".tmp", "w", encoding="utf-8") as f: json.dump(data, f)
            os.replace(path + ".tmp", path)
            return data
        except Exception as e:
            ERRORS["sats"] = f"{time.strftime('%H:%M')} {group}: {type(e).__name__} (받아 둔 것으로 그림)" if age is not None else f"{time.strftime('%H:%M')} {group}: {type(e).__name__}"
            if age is None: raise
            return {**saved(), "old": True}
    return cached(f"sats:{group}", 3600, make)
