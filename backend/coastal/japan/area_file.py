"""일본 쓰나미 구역 파일 읽기."""
import json
import re

from coastal.japan.geometry import _valid_area

def _read_areas(path):
    try:
        with open(path, encoding="utf-8") as f:
            body = json.load(f)
    except (OSError, ValueError, RecursionError):
        return {}
    rows = body.get("areas") if isinstance(body, dict) else None
    if not isinstance(rows, dict):
        return {}
    return {code: area for code, area in rows.items()
            if re.fullmatch(r"[0-9]{3}", code) and isinstance(area, dict) and _valid_area(area)}
