"""일본 기상청 지진 발표와 관제 레이어."""
from seismic.combine import merge_bulletins
import re
import time
from datetime import datetime

import requests
from seismic.labels import PREF_KO, SHINDO_KO

JMA_LIST = "https://www.jma.go.jp/bosai/quake/data/list.json"
JMA = {"at": 0.0, "rows": None, "error": ""}
def layer_jma(q):
    """레이어 '기상청 지진 정보' — 기상청 지진 목록(1분 보관)을 지진마다 하나로: 진원은 진원이 있는 마지막 발표, 진도는 진도가 있는 마지막 발표. 7일 안, 진원이 있는 것"""
    cols = ["lon", "lat", "mag", "name", "ts", "depth", "maxi", "shindo", "prefs", "title", "en"]
    if JMA["rows"] is None or time.time() - JMA["at"] > 60:
        try:
            lst = requests.get(JMA_LIST, timeout=10, headers={"User-Agent": "Mozilla/5.0 (AISiLa Terminal; personal viewer)"}).json()
            by = merge_bulletins(lst)
            rows, cut = [], time.time() - 7 * 86400
            rank = ["1", "2", "3", "4", "5-", "5+", "6-", "6+", "7"]
            for eid, qd in by.items():
                if qd.get("lat") is None: continue
                try: ts = int(datetime.fromisoformat(qd["at"]).timestamp())
                except (TypeError, ValueError): continue
                if ts < cut: continue
                prefs = sorted(qd.get("int") or [], key=lambda p: -rank.index(p.get("maxi")) if p.get("maxi") in rank else 0)
                text = " · ".join(f"{PREF_KO[int(p['code'])] if str(p.get('code', '')).isdigit() and int(p['code']) < len(PREF_KO) else p.get('code')} {SHINDO_KO.get(p.get('maxi'), p.get('maxi') or '')}" for p in prefs[:12])
                mx = qd.get("maxi") or ""
                rows.append([round(qd["lon"], 3), round(qd["lat"], 3), float(qd["mag"]) if re.match(r"^[\d.]+$", str(qd.get("mag") or "")) else 0, qd.get("anm") or "진원 조사 중", ts,
                             round(qd["depth"]) if qd.get("depth") is not None else None, mx, SHINDO_KO.get(mx, mx or "–"), text, qd.get("ttl") or "", qd.get("en") or ""])
            rows.sort(key=lambda r: r[4])  # 새것이 위에 그려지게
            JMA.update(at=time.time(), rows=rows, error="")
        except Exception as e:
            JMA.update(at=time.time() - 30, error=f"기상청 지진 목록을 받지 못했습니다 ({type(e).__name__})")  # 30초 뒤 다시
            if JMA["rows"] is None: return {"cols": cols, "rows": [], "every": 30, "error": JMA["error"]}
    return {"cols": cols, "rows": JMA["rows"], "every": 60}
