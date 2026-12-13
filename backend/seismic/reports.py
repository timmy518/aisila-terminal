"""일본 기상청 지진 발표와 관제 레이어."""
from seismic.rows import report_rows
from seismic.combine import merge_bulletins
import time

import requests

JMA_LIST = "https://www.jma.go.jp/bosai/quake/data/list.json"
JMA = {"at": 0.0, "rows": None, "error": ""}
def layer_jma(q):
    """레이어 '기상청 지진 정보' — 기상청 지진 목록(1분 보관)을 지진마다 하나로: 진원은 진원이 있는 마지막 발표, 진도는 진도가 있는 마지막 발표. 7일 안, 진원이 있는 것"""
    cols = ["lon", "lat", "mag", "name", "ts", "depth", "maxi", "shindo", "prefs", "title", "en"]
    if JMA["rows"] is None or time.time() - JMA["at"] > 60:
        try:
            lst = requests.get(JMA_LIST, timeout=10, headers={"User-Agent": "Mozilla/5.0 (AISiLa Terminal; personal viewer)"}).json()
            by = merge_bulletins(lst)
            rows = report_rows(by)
            JMA.update(at=time.time(), rows=rows, error="")
        except Exception as e:
            JMA.update(at=time.time() - 30, error=f"기상청 지진 목록을 받지 못했습니다 ({type(e).__name__})")  # 30초 뒤 다시
            if JMA["rows"] is None: return {"cols": cols, "rows": [], "every": 30, "error": JMA["error"]}
    return {"cols": cols, "rows": JMA["rows"], "every": 60}
