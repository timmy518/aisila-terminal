"""암호화 보관함 문서 읽기."""
import json
import os

from vault_store.cache import _VAULT_CACHE
from vault_store.format import ALGORITHM, VERSION, VaultError
from vault_store.paths import vault_path

def _load_vault_doc():
    path = vault_path()
    try:
        st = os.stat(path)
    except FileNotFoundError:
        return None
    except OSError as e:
        raise VaultError("암호화 키 파일에 접근할 수 없습니다") from e
    stamp = (st.st_mtime_ns, st.st_size)
    if _VAULT_CACHE["path"] == path and _VAULT_CACHE["stamp"] == stamp and _VAULT_CACHE["doc"] is not None:
        return _VAULT_CACHE["doc"]
    try:
        with open(path, "r", encoding="utf-8") as f:
            doc = json.load(f)
    except (OSError, ValueError) as e:
        raise VaultError("암호화 키 파일을 읽지 못했습니다") from e
    if not isinstance(doc, dict) or doc.get("v") != VERSION or doc.get("alg") != ALGORITHM or not isinstance(doc.get("keys"), dict):
        raise VaultError("암호화 키 파일 구조가 올바르지 않습니다")
    _VAULT_CACHE.update(path=path, stamp=stamp, doc=doc)
    return doc
