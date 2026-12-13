"""국내 조위 기준 저장과 재사용."""
import json
import os

from coastal.calibration import calibrate
from coastal.korea.clock import kday
from coastal.korea.history import baseline_series
from coastal.korea.state import STATE
from coastal.korea.stations import STATIONS
from coastal.paths import BASE_FILE
from coastal.residuals import residual

def baseline():
    """관측소마다 p999 (지난 이틀) — 하루 한 번. 파일에 남겨 재시작 뒤에도 쓴다"""
    b = STATE["base"]
    if b is None:
        try:
            with open(BASE_FILE, encoding="utf-8") as f: b = json.load(f); STATE["base"] = b
        except (OSError, ValueError): b = None
    if b and b.get("day") == kday(): return b
    out = {"day": kday(), "p999": {}, "how": "지난 이틀 1분 조위 · 3점 중앙값 · [t-105,t-15] 2차식 → 15분 어긋남 최대의 상위 0.1%"}
    for code in STATIONS:
        y = baseline_series(code)
        value = calibrate(y, residual)
        if value is not None:
            out["p999"][code] = value
    if out["p999"]:
        os.makedirs(os.path.dirname(BASE_FILE), exist_ok=True)
        with open(BASE_FILE, "w", encoding="utf-8") as f: json.dump(out, f, ensure_ascii=False, indent=1)
        STATE["base"] = out
    return out
