"""기상청 독립 실행 시 설정 및 캐시."""
import json
import time

import secret_vault
from weather_kr.paths import SETTINGS_FILE

_MEM = {}


def _conf(name):
    if secret_vault.is_secret_key(name):
        return secret_vault.get_secret(name)
    hit = _MEM.get("settings")
    if not hit or time.time() - hit[0] > 10:
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f: hit = (time.time(), json.load(f))
        except Exception: hit = (time.time(), {})
        _MEM["settings"] = hit
    return str(hit[1].get(name) or "").strip()


def _cached(key, ttl, make):
    hit, now = _MEM.get(key), time.time()
    if hit and now - hit[0] < ttl: return hit[1]
    try: value = make()
    except Exception:
        if not hit: raise
        _MEM[key] = (now - ttl + min(60, ttl), hit[1])
        return hit[1]
    _MEM[key] = (now, value)
    return value
