"""마스터키 파일 읽기."""
import os

from vault_store.cache import _KEY_CACHE
from vault_store.format import VaultError
from vault_store.keys import _key_fingerprint, _parse_master_key
from vault_store.paths import master_key_path

def _load_master_key():
    path = master_key_path()
    try:
        st = os.stat(path)
    except FileNotFoundError as e:
        raise VaultError("마스터키 파일이 없습니다") from e
    except OSError as e:
        raise VaultError("마스터키 파일에 접근할 수 없습니다") from e
    stamp = (st.st_mtime_ns, st.st_size)
    if _KEY_CACHE["path"] == path and _KEY_CACHE["stamp"] == stamp and _KEY_CACHE["key"] is not None:
        return _KEY_CACHE["key"], _KEY_CACHE["key_id"]
    try:
        with open(path, "rb") as f:
            raw = f.read()
    except OSError as e:
        raise VaultError("마스터키 파일을 읽지 못했습니다") from e
    key = _parse_master_key(raw)
    kid = _key_fingerprint(key)
    _KEY_CACHE.update(path=path, stamp=stamp, key=key, key_id=kid)
    return key, kid
