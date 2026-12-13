"""보관함 상태 보고."""
import os

from vault_store.cache import _LOCK
from vault_store.document import _load_vault_doc
from vault_store.format import ALGORITHM, VaultError
from vault_store.master import _load_master_key
from vault_store.paths import master_key_path, vault_path

def status():
    """외부·상태 API에 안전하게 내보낼 수 있는 요약 정보(비밀값·호스트 경로 미포함)."""
    vpath = vault_path()
    mpath = master_key_path()
    v_exists = os.path.isfile(vpath)
    m_exists = os.path.isfile(mpath)
    try:
        with _LOCK:
            _, kid = _load_master_key()
            doc = _load_vault_doc()
            if doc is not None and doc.get("key_id") and doc.get("key_id") != kid:
                raise VaultError("마스터키 지문(key_id)이 암호화 파일과 일치하지 않습니다")
            count = len(doc["keys"]) if doc else 0
            return {
                "ok": True,
                "alg": ALGORITHM,
                "vault_exists": v_exists,
                "master_exists": m_exists,
                "key_id": kid,
                "count": count,
                "updated_at": (doc or {}).get("updated_at") or "",
                "error": "",
            }
    except VaultError as e:
        return {
            "ok": False,
            "alg": ALGORITHM,
            "vault_exists": v_exists,
            "master_exists": m_exists,
            "key_id": "",
            "count": 0,
            "updated_at": "",
            "error": str(e),
        }
