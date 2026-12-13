"""보관함 검사기 조회."""
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from vault_store.cache import _LOCK
from vault_store.document import _load_vault_doc
from vault_store.entries import _decrypt_entry
from vault_store.format import VaultError
from vault_store.master import _load_master_key

def list_names():
    """저장된 키 이름 목록만 반환한다(값은 절대 반환하지 않는다)."""
    with _LOCK:
        doc = _load_vault_doc()
        if not doc:
            return []
        return sorted(doc["keys"].keys())


def all_secret_values():
    """커밋 전 개인정보 검사기(tools/privacy_check.py) 전용: 메모리 안에서만 전 항목 복호화 사전을 반환한다."""
    with _LOCK:
        master, kid = _load_master_key()
        doc = _load_vault_doc()
        if doc is None:
            return {}
        if doc.get("key_id") and doc.get("key_id") != kid:
            raise VaultError("마스터키 지문(key_id)이 암호화 파일과 일치하지 않습니다")
        aesgcm = AESGCM(master)
        return {name: _decrypt_entry(aesgcm, name, entry) for name, entry in doc["keys"].items()}
