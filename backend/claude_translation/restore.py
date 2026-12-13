"""번역 사용량 복원."""
import json

from claude_translation.files import USAGE_FILE
from claude_translation.state import COUNTERS, U

def _load():
    if U["loaded"]: return
    U["loaded"] = True
    try:
        with open(USAGE_FILE, "r", encoding="utf-8") as f: U.update({k: v for k, v in json.load(f).items() if k in COUNTERS})
    except (OSError, ValueError): pass
