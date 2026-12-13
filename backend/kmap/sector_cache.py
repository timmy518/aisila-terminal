"""국내 지도 업종 캐시."""
import json
import os
import threading
import time

from kmap.files import DATA_DIR, SECT_FILE
from kmap.sector_source import SECT, build_sectors

SECT_TTL, SECT_RETRY = 20 * 3600, 600  # 업종 자료를 다시 받는 간격 · 실패하면 10분 뒤 다시
SECT_LOCK = threading.Lock()


def _refresh_sectors():
    try:
        data = build_sectors()
        os.makedirs(DATA_DIR, exist_ok=True)
        with open(SECT_FILE + ".tmp", "w", encoding="utf-8") as f: json.dump(data, f, ensure_ascii=False)
        os.replace(SECT_FILE + ".tmp", SECT_FILE)
        SECT.update(data=data, error=None, progress="")
    except Exception as e:  # 토스 열쇠가 없거나 막혔으면 그대로 알린다 (옛 자료가 있으면 그것으로 그린다)
        SECT.update(error=(type(e).__name__ + ": " + str(e))[:200], progress="")
        print("[kr_map] 업종 받기 실패:", SECT["error"], flush=True)
    finally:
        SECT["busy"] = False


def ensure_sectors():
    """자료가 없거나 하루가 지났으면 뒤에서 다시 받는다(요청은 기다리지 않는다 — 처음 한 번은 섹터 수만큼 불러 1~2분 걸릴 수 있다)."""
    with SECT_LOCK:
        if SECT["data"] is None:
            try:
                with open(SECT_FILE, encoding="utf-8") as f: SECT["data"] = json.load(f)
            except (OSError, ValueError): pass
        stale = SECT["data"] is None or time.time() - (SECT["data"] or {}).get("ts", 0) > SECT_TTL
        if stale and not SECT["busy"] and time.time() - SECT["tried"] > (SECT_RETRY if SECT["error"] else 0):
            SECT.update(busy=True, tried=time.time(), progress="시작")
            threading.Thread(target=_refresh_sectors, daemon=True).start()
