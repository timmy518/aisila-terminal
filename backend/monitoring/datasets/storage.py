"""관제 자료 파일 생성·재사용."""
import json
import os
import threading
import time

from fastapi import HTTPException

from monitoring.cache import ERRORS, cached
from monitoring.paths import SET_DIR

# The atlas entry point registers builders after their imports have finished.
SETS = {}

BUILDING = set()


def set_path(name): return os.path.join(SET_DIR, name + ".json")


def make_set(name):
    data = SETS[name][0]()
    os.makedirs(SET_DIR, exist_ok=True)
    with open(set_path(name) + ".tmp", "w", encoding="utf-8") as f: json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(set_path(name) + ".tmp", set_path(name))


def _remake(name):
    try: make_set(name); ERRORS.pop("set " + name, None)
    except Exception as e: ERRORS["set " + name] = f"{time.strftime('%H:%M')} {type(e).__name__}: {str(e)[:100]}"
    finally: BUILDING.discard(name)


def ensure_set(name):
    """파일이 없으면 지금 만들고, 오래됐으면 일단 있는 것을 쓰면서 뒤에서 다시 만든다."""
    path, made = set_path(name), SETS.get(name)
    if not os.path.exists(path):
        if not made: raise HTTPException(status_code=404, detail="없는 자료")
        try: make_set(name)
        except Exception as e: raise HTTPException(status_code=502, detail=f"{name} 자료를 만들지 못했습니다 ({type(e).__name__})")
    elif made and time.time() - os.path.getmtime(path) > made[1] * 86400 and name not in BUILDING:
        BUILDING.add(name)
        os.utime(path, None)  # 실패해도 곧바로 다시 시도하지 않게 시각을 지금으로
        threading.Thread(target=_remake, args=(name,), daemon=True).start()
    return path


def read_set(name):
    path = ensure_set(name)
    def read():
        with open(path, "r", encoding="utf-8") as f: return json.load(f)
    return cached(f"set:{name}:{os.path.getmtime(path)}", 86400, read)
