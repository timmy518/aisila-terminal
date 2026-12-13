"""국내 지수 구성 캐시."""
import json
import os
import threading
import time

from kmap.constituents import CONS_RETRY, CONS_TTL, fetch_cons
from kmap.files import CONS_FILE, DATA_DIR

CONS = {"data": None, "busy": set(), "tried": {}, "error": {}}  # data: {지수: {"ts", "date", "src", "codes": {종목코드: 이름}}}
CONS_LOCK = threading.Lock()


def _refresh_cons(idx):
    # 게시용에서 웹 자동 수집 중지
    # try:
    #     got = fetch_cons(idx)
    #     with CONS_LOCK:
    #         data = dict(CONS["data"] or {})
    #         data[idx] = got
    #         CONS["data"] = data
    #         CONS["error"].pop(idx, None)
    #         os.makedirs(DATA_DIR, exist_ok=True)
    #         with open(CONS_FILE + ".tmp", "w", encoding="utf-8") as f: json.dump(data, f, ensure_ascii=False)
    #         os.replace(CONS_FILE + ".tmp", CONS_FILE)
    # except Exception as e:  # 운용사 누리집이 막히거나 자료 꼴이 바뀌었으면 알린다 (받아 둔 명단이 있으면 그것으로, 없으면 근사로 그린다)
    #     CONS["error"][idx] = (type(e).__name__ + ": " + str(e))[:200]
    #     print("[kr_map] 구성 종목 받기 실패:", idx, CONS["error"][idx], flush=True)
    # finally:
    #     with CONS_LOCK: CONS["busy"].discard(idx)
    return None


def ensure_cons(idx):
    # 게시용에서 웹 자동 수집 중지
    # """구성 종목이 없거나 CONS_TTL 이 지났으면 뒤에서 다시 받는다. 아직 하나도 없을 때만 5초까지 기다린다(한 번 요청이라 보통 1초 안)."""
    # th, have = None, None
    # with CONS_LOCK:
    #     if CONS["data"] is None:
    #         try:
    #             with open(CONS_FILE, encoding="utf-8") as f: CONS["data"] = json.load(f)
    #         except (OSError, ValueError): pass
    #         if not isinstance(CONS["data"], dict): CONS["data"] = {}
    #     have = cons_of(idx)
    #     stale = not have or time.time() - (have.get("ts") or 0) > CONS_TTL
    #     if stale and idx not in CONS["busy"] and time.time() - CONS["tried"].get(idx, 0) > (CONS_RETRY if idx in CONS["error"] else 0):
    #         CONS["busy"].add(idx)
    #         CONS["tried"][idx] = time.time()
    #         th = threading.Thread(target=_refresh_cons, args=(idx,), daemon=True)
    # if th:
    #     th.start()
    #     if not have: th.join(5)
    return None


def cons_of(idx):
    # 게시용에서 웹 자동 수집 중지
    # """받아 둔 실제 구성 종목 {"ts", "date", "src", "codes"} — 없거나 꼴이 틀리면 None"""
    # got = (CONS["data"] or {}).get(idx)
    # return got if isinstance(got, dict) and isinstance(got.get("codes"), dict) and got["codes"] else None
    return None
