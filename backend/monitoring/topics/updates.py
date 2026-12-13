"""기사 집계 갱신 주기."""
import re
import threading
import time
from datetime import datetime, timedelta

from monitoring.cache import ERRORS
from monitoring.http import fetch
from monitoring.records import table
from monitoring.topics.archives import GD, _gd_file

def _gd_run():
    while time.time() - GD["seen"] < 900:
        try:
            newest = re.search(r"(\d{14})\.export", fetch("http://data.gdeltproject.org/gdeltv2/lastupdate.txt", timeout=20).text).group(1)
            at = datetime.strptime(newest, "%Y%m%d%H%M%S")
            for back in range(16):  # 처음에는 지난 4시간치를 채우고, 그 뒤로는 새 파일만
                name = (at - timedelta(minutes=15 * back)).strftime("%Y%m%d%H%M%S")
                if name in GD["files"]: continue
                try: _gd_file(name); GD["files"].add(name)
                except Exception: pass
            GD["last"], limit = newest, time.time() - 86400
            for key in [k for k, e in list(GD["events"].items()) if e[4] < limit]: GD["events"].pop(key, None)
            ERRORS.pop("conflict", None)
        except Exception as e: ERRORS["conflict"] = f"{time.strftime('%H:%M')} {type(e).__name__}: {str(e)[:100]}"
        time.sleep(300)
    GD["thread"] = None


def live_conflict(q):
    """세계 언론에 잡힌 충돌·시위 (GDELT). 보는 동안 15분마다 새 파일을 더해 최대 24시간치를 쥐고 있는다."""
    GD["seen"] = time.time()
    if not GD["thread"]:
        GD["thread"] = threading.Thread(target=_gd_run, daemon=True)
        GD["thread"].start()
    rows = sorted(GD["events"].values(), key=lambda e: -e[4])[:6000]
    return table(["lon", "lat", "name", "kind", "ts", "link", "place", "who", "whom", "mentions"], rows, loading=not GD["files"], newest=GD["last"])
