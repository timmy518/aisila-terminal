"""번역 사용량 합산과 저장."""
import json
import os
import time

from claude_translation.files import USAGE_FILE
from claude_translation.models import PRICE
from claude_translation.restore import _load
from claude_translation.state import COUNTERS, LOCK, U

def _count(model, usage, titles):
    month = time.strftime("%Y-%m")
    with LOCK:
        _load()
        if U["month"] != month: U.update(month=month, usd=0.0, models={}, retries=0, to_next=0, refusals=0, num_haiku=0, num_sonnet=0, num_left=0, batch_redo=0, sonnet_lang=0, sonnet_failed=0)
        m = U["models"].setdefault(model, {"calls": 0, "titles": 0, "in": 0, "out": 0, "usd": 0.0})
        i, o = int(usage.get("input_tokens") or 0), int(usage.get("output_tokens") or 0)
        cost = (i * PRICE[model][0] + o * PRICE[model][1]) / 1e6
        m["calls"] += 1; m["titles"] += titles; m["in"] += i; m["out"] += o; m["usd"] = round(m["usd"] + cost, 6)
        U["usd"] = round(U["usd"] + cost, 6)
        try:
            with open(USAGE_FILE + ".tmp", "w", encoding="utf-8") as f: json.dump({k: U[k] for k in COUNTERS}, f)
            os.replace(USAGE_FILE + ".tmp", USAGE_FILE)
        except OSError: pass
