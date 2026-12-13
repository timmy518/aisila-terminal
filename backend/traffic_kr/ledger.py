"""교통정보 월별 기록 저장."""
import atexit
import json
import os
import time

from traffic_kr.clock import kst
from traffic_kr.files import DATA_DIR, USAGE_FILE
from traffic_kr.state import LOCK, SAVED, USE

def _roll():
    """달(한국 시각)이 바뀌었으면 0부터. 처음 불릴 때는 파일에 남은 이달 치를 이어받는다 (LOCK 안에서 부른다)"""
    month = kst("%Y-%m")
    if USE["month"] == month: return
    kept = {}
    if not USE["month"]:
        try:
            with open(USAGE_FILE, "r", encoding="utf-8") as f: kept = json.load(f)
        except Exception: kept = {}
    USE.update(month=month, calls=0, by={}, days={}, api={}, api_h={}, refused_until=0.0, refused_at="", refused_api={}, stopped={})
    if kept.get("month") == month:
        USE["calls"] = int(kept.get("calls") or 0)
        for name in ("by", "days", "api"): USE[name] = {str(k): int(v) for k, v in (kept.get(name) or {}).items()}
        USE["api_h"] = {str(h): {str(k): int(v) for k, v in (c or {}).items()} for h, c in (kept.get("api_h") or {}).items()}
        USE["refused_api"] = {str(k): float(v) for k, v in (kept.get("refused_api") or {}).items()}
        USE["refused_until"], USE["refused_at"] = float(kept.get("refused_until") or 0), str(kept.get("refused_at") or "")


def _save(force=False):
    if not force and time.time() - SAVED["at"] < 5: return
    SAVED["at"] = time.time()
    with LOCK: snap = json.dumps({k: USE[k] for k in ("month", "calls", "by", "days", "api", "api_h", "refused_until", "refused_at", "refused_api")}, ensure_ascii=False)
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        tmp = USAGE_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f: f.write(snap)
        os.replace(tmp, USAGE_FILE)
    except Exception: pass  # 못 적어도 세는 일은 메모리에서 계속한다


atexit.register(lambda: USE["month"] and _save(True))  # 서버를 끌 때 마지막 몇 건까지 적어 둔다 (한 번도 세지 않았으면 쓰지 않는다 — 이 모듈만 불러 쓰는 PC 스크립트가 빈 파일을 만들지 않게)
