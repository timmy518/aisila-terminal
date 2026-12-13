"""보관함 캐시와 잠금."""
import threading

_LOCK = threading.RLock()
_KEY_CACHE = {"path": "", "stamp": None, "key": None, "key_id": ""}
_VAULT_CACHE = {"path": "", "stamp": None, "doc": None}


def clear_cache():
    """테스트·키 교체 시 메모리 캐시를 비운다."""
    with _LOCK:
        _KEY_CACHE.update(path="", stamp=None, key=None, key_id="")
        _VAULT_CACHE.update(path="", stamp=None, doc=None)
