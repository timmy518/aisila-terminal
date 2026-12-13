"""보관함 항목 저장·삭제."""
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from vault_store.atomic import _atomic_write_json
from vault_store.cache import _LOCK, _VAULT_CACHE
from vault_store.document import _load_vault_doc
from vault_store.entries import _encrypt_entry
from vault_store.errors import _record_error
from vault_store.format import ALGORITHM, VERSION, VaultError, _now_iso
from vault_store.master import _load_master_key
from vault_store.paths import vault_path

def set_many(mapping):
    """여러 키를 한 번의 원자적 쓰기로 저장·삭제한다. 빈 값이면 해당 키를 제거한다."""
    if not isinstance(mapping, dict):
        raise ValueError("mapping must be a dict")
    with _LOCK:
        master, kid = _load_master_key()
        doc = _load_vault_doc()
        if doc is None:
            doc = {"v": VERSION, "alg": ALGORITHM, "key_id": kid, "updated_at": _now_iso(), "keys": {}}
        else:
            if doc.get("key_id") and doc.get("key_id") != kid:
                raise VaultError("마스터키 지문(key_id)이 암호화 파일과 일치하지 않습니다")
            doc = {"v": VERSION, "alg": ALGORITHM, "key_id": kid, "updated_at": _now_iso(), "keys": dict(doc["keys"])}
        aesgcm = AESGCM(master)
        for raw_name, raw_val in mapping.items():
            name = str(raw_name or "").strip()
            if not name:
                continue
            val = str(raw_val or "").strip()
            if not val:
                doc["keys"].pop(name, None)
            else:
                doc["keys"][name] = _encrypt_entry(aesgcm, name, val)
        path = vault_path()
        _atomic_write_json(path, doc)
        st = os.stat(path)
        _VAULT_CACHE.update(path=path, stamp=(st.st_mtime_ns, st.st_size), doc=doc)
        _record_error("")
        return len(doc["keys"])


def set_secret(name, value):
    return set_many({name: value})


def delete_secret(name):
    return set_many({name: ""})
