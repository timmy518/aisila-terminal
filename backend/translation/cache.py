"""번역 이력 저장·복원."""
import json
import os
import time

from markets.settings import DATA_DIR
from translation.engines import TR
from translation.links import TR_LINK_KO, _link_only

TR_FILE = os.path.join(DATA_DIR, "translations.json")

TR_CACHE_MAX = 200000  # 번역 캐시 상한 (10-28 25,000→200,000: 뉴스 하루치 외국어 약 7만 + 소셜 48시간을 다 담아야 밀려난 것을 다시 번역하는 일이 없다. 메모리 약 60MB)
TR_LOG = TR_FILE + "l"  # translations.jsonl — 새 번역은 한 줄씩 덧붙이고, TR_COMPACT_SEC 마다 한 번 translations.json 을 통째로 다시 쓴다 (수십 MB를 매번 다시 쓰지 않게)
TR_COMPACT_SEC = 1800


def _tr_cache():
    if TR["cache"] is None:
        try:
            with open(TR_FILE, "r", encoding="utf-8") as f: cache = json.load(f)
        except (OSError, ValueError): cache = {}
        try:  # 마지막 통째 저장 뒤에 덧붙인 번역
            with open(TR_LOG, "r", encoding="utf-8") as f:
                for line in f:
                    try:
                        t, ko = json.loads(line)
                        cache[t] = ko
                    except (ValueError, TypeError): pass  # 쓰다 끊긴 마지막 줄 등
        except OSError: pass
        for t in [t for t in cache if cache[t] != TR_LINK_KO and _link_only(t)]: cache[t] = TR_LINK_KO  # 전에 번역해 둔 '링크만 있는 글'도 '(링크)'로 (10-28)
        TR["cache"], TR["saved_at"] = cache, time.time()
    return TR["cache"]


def _tr_save(new):
    """새 번역 저장: 보통은 translations.jsonl 에 한 줄씩 덧붙이고, 30분마다 translations.json 을 통째로 다시 쓴 뒤 덧붙인 파일을 비운다"""
    cache = TR["cache"]
    if len(cache) > TR_CACHE_MAX:
        for old in list(cache)[:len(cache) - TR_CACHE_MAX]: del cache[old]  # 오래 넣은 것부터 버린다
    if time.time() - TR.get("saved_at", 0) >= TR_COMPACT_SEC:
        with open(TR_FILE + ".tmp", "w", encoding="utf-8") as f: json.dump(cache, f, ensure_ascii=False)
        os.replace(TR_FILE + ".tmp", TR_FILE)
        open(TR_LOG, "w", encoding="utf-8").close()
        TR["saved_at"] = time.time()
    else:
        with open(TR_LOG, "a", encoding="utf-8") as f:
            f.write("".join(json.dumps([t, ko], ensure_ascii=False) + "\n" for t, ko in new.items()))
