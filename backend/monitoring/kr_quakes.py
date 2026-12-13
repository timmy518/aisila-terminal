"""한국 기상청 지진 목록."""
import time

import kma
from monitoring.quake_cache import C, LOCK

def kma_quakes():
    """기상청 지진 목록 7일 (60초 보관) → [lon, lat, name, mag, int, kind(국내/국외), rem, ts]. 열쇠(kma_key)가 없으면 빈 목록"""
    with LOCK:
        at, rows, err = C["kma"]
        if rows is not None and time.time() - at < 60: return rows, err
    if not kma.conf("kma_key"):
        C["kma"] = (time.time(), [], "기상청 열쇠(kma_key) 없음"); return [], "기상청 열쇠(kma_key) 없음"
    try:
        text = kma.hub_text(kma.T01 + "eqk_list.php", {"tm1": kma.ymd(kma.kst_now(7 * 1440)), "tm2": kma.ymd(kma.kst_now()), "disp": "0", "help": "0"}, "eqk")
        rows, err = kma.parse_eqk(text)["rows"], ""
    except Exception as e:
        rows, err = (C["kma"][1] or []), f"기상청 지진 목록을 받지 못했습니다 ({type(e).__name__})"
    C["kma"] = (time.time(), rows, err)
    return rows, err
