"""국제 조위 기준 자료 저장."""
import json
import os
import time

from coastal.calibration import calibrate
from coastal.ioc.directory import DIR
from coastal.ioc.residuals import residual
from coastal.ioc.rules import utcday
from coastal.ioc.series import series
from coastal.ioc.state import STATE

def baseline(items):
    """관측소마다 p999 (지난 이틀) — 하루 한 번(UTC 날짜). 파일에 남겨 재시작 뒤에도 쓴다"""
    path = os.path.join(DIR, "baseline.json")
    b = STATE["base"]
    if b is None:
        try:
            with open(path, encoding="utf-8") as f: b = json.load(f); STATE["base"] = b
        except (OSError, ValueError): b = None
    today = bool(b) and b.get("day") == utcday()
    todo = [st for st in items if not today or st["code"] not in b.get("tried", [])]  # 오늘 이미 잰 곳은 건너뛴다 (새로 생긴 관측소만)
    if not todo: return b or {}
    out = {"day": utcday(), "p999": dict((b or {}).get("p999", {})), "tried": list(b.get("tried", [])) if today else [], "how": "지난 이틀 1분 해수면 · 3점 중앙값 · [t-105,t-15] 2차식 → 15분 어긋남 최대의 상위 0.1%"}
    for st in todo:
        out["tried"].append(st["code"])
        try: g, _ = series(st, 2 * 1440)
        except Exception: continue
        finally: time.sleep(0.5)
        value = calibrate(g, residual)
        if value is not None:
            out["p999"][st["code"]] = value
    os.makedirs(DIR, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f: json.dump(out, f, ensure_ascii=False, indent=1)
    STATE["base"] = out
    return out
