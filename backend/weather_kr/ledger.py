"""기상청 일별 사용량 저장."""
import atexit
import json
import os
import time

from weather_kr.clock import today
from weather_kr.counters import SAVED, USE
from weather_kr.paths import USAGE_FILE

def _roll():
    """날짜(한국 시각)가 바뀌었으면 계수기를 새로. 처음 불릴 때는 파일에 남은 오늘 치를 이어받는다"""
    day = today()
    if USE["day"] == day: return
    kept = {}
    if not USE["day"]:
        try:
            with open(USAGE_FILE, "r", encoding="utf-8") as f: kept = json.load(f)
        except Exception: kept = {}
    USE.update(day=day, calls=0, bytes=0, lab_calls=0, lab_bytes=0, by={}, refused=0, last_error="")
    if kept.get("day") == day:
        for k in ("calls", "bytes", "lab_calls", "lab_bytes", "refused"): USE[k] = int(kept.get(k) or 0)
        USE["by"] = {str(k): [int(v[0]), int(v[1])] for k, v in (kept.get("by") or {}).items() if isinstance(v, list) and len(v) == 2}


def _save(force=False):
    # 호출과 사용량 조회가 없었던 프로세스는 저장된 기록을 아직 읽지 않았다.
    if not USE["day"]:
        return
    if not force and time.time() - SAVED["at"] < 5: return
    SAVED["at"] = time.time()
    try:
        tmp = USAGE_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f: json.dump({k: USE[k] for k in ("day", "calls", "bytes", "lab_calls", "lab_bytes", "by", "refused")}, f, ensure_ascii=False)
        os.replace(tmp, USAGE_FILE)
    except Exception: pass  # 못 적어도 세는 일은 메모리에서 계속한다


atexit.register(lambda: _save(True))  # 서버를 끌 때 마지막 몇 건까지 적어 둔다
