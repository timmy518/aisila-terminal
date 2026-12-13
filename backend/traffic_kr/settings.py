"""교통정보 한도 설정과 수기 기록."""
import json
import time

from traffic_kr.clock import kst
from traffic_kr.files import SETTINGS_FILE
from traffic_kr.limits import DEFAULT_LIMIT
from traffic_kr.state import LIMIT, SEED

def _settings():
    with open(SETTINGS_FILE, "r", encoding="utf-8") as f: return json.load(f)


def limit():
    """API 하나의 이달 한도 (settings.json 의 its_month_limit — 1분마다 다시 읽는다)"""
    if time.time() - LIMIT["at"] > 60:
        LIMIT["at"] = time.time()
        try:
            v = _settings().get("its_month_limit")
            LIMIT["value"] = min(DEFAULT_LIMIT, max(1000, int(v))) if v not in (None, "") else DEFAULT_LIMIT
        except Exception: LIMIT["value"] = DEFAULT_LIMIT
    return LIMIT["value"]


def seed():
    """그쪽 화면에서 옮겨 적은 이달 쓴 양 (settings.json 의 its_month_seed — 1분마다 다시 읽는다). 이달 것이 아니면 빈 것"""
    if time.time() - SEED["at"] > 60:
        SEED["at"] = time.time()
        try:
            v = _settings().get("its_month_seed") or {}
            SEED["value"] = v if isinstance(v, dict) and v.get("month") == kst("%Y-%m") else {}
        except Exception: SEED["value"] = {}
    return SEED["value"]
