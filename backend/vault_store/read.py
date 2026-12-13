"""보관함 항목 읽기."""
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from vault_store.cache import _LOCK
from vault_store.document import _load_vault_doc
from vault_store.entries import _decrypt_entry
from vault_store.errors import _record_error
from vault_store.format import VaultError
from vault_store.master import _load_master_key

def get_secret(name, *, strict=False):
    """호출 순간에만 메모리 안에서 해당 키 1개를 AES-256-GCM 복호화해 반환한다.
    strict=True 는 마스터키 누락·위변조 시 VaultError 를 그대로 올린다(auth.py fail-closed 용).
    strict=False 는 오류를 한 번 기록하고 빈 문자열을 반환한다."""
    key_name = str(name or "").strip()
    if not key_name:
        return ""
    try:
        with _LOCK:
            master, kid = _load_master_key()
            doc = _load_vault_doc()
            if doc is None:
                _record_error("")
                return ""
            if doc.get("key_id") and doc.get("key_id") != kid:
                raise VaultError("마스터키 지문(key_id)이 암호화 파일과 일치하지 않습니다")
            entry = doc["keys"].get(key_name)
            if entry is None:
                _record_error("")
                return ""
            val = _decrypt_entry(AESGCM(master), key_name, entry).strip()
            _record_error("")
            return val
    except VaultError as e:
        _record_error(str(e))
        if strict:
            raise
        return ""


def has_secret(name, *, strict=False):
    return bool(get_secret(name, strict=strict))
