"""보관함 키 교체."""
import base64
import os
import threading

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from vault_store.atomic import _atomic_write_json
from vault_store.cache import _LOCK, clear_cache
from vault_store.document import _load_vault_doc
from vault_store.entries import _decrypt_entry, _encrypt_entry
from vault_store.format import ALGORITHM, KEY_BYTES, VERSION, VaultError, _now_iso
from vault_store.keys import _key_fingerprint
from vault_store.master import _load_master_key
from vault_store.paths import master_key_path, vault_path

def rotate_master_key():
    """새 마스터키를 만들고 모든 항목을 새 Nonce로 재암호화해 원자적으로 교체한다."""
    with _LOCK:
        old_master, old_kid = _load_master_key()
        doc = _load_vault_doc()
        if doc is None:
            raise VaultError("재암호화할 암호화 키 파일이 없습니다")
        if doc.get("key_id") and doc.get("key_id") != old_kid:
            raise VaultError("현재 마스터키 지문(key_id)이 일치하지 않습니다")
        old_aes = AESGCM(old_master)
        plain_map = {name: _decrypt_entry(old_aes, name, entry) for name, entry in doc["keys"].items()}

        new_master = os.urandom(KEY_BYTES)
        new_kid = _key_fingerprint(new_master)
        new_aes = AESGCM(new_master)
        new_doc = {
            "v": VERSION,
            "alg": ALGORITHM,
            "key_id": new_kid,
            "updated_at": _now_iso(),
            "keys": {name: _encrypt_entry(new_aes, name, val) for name, val in plain_map.items()},
        }
        # 쓰기 전 메모리 왕복 검증
        for name, val in plain_map.items():
            if _decrypt_entry(new_aes, name, new_doc["keys"][name]) != val:
                raise VaultError("재암호화 왕복 검증 실패")

        mpath = master_key_path()
        vpath = vault_path()
        encoded_key = (base64.b64encode(new_master).decode("ascii") + "\n").encode("ascii")
        ktmp = f"{mpath}.tmp.{os.getpid()}.{threading.get_ident()}"
        try:
            with open(ktmp, "wb") as f:
                f.write(encoded_key)
                f.flush()
                os.fsync(f.fileno())
            try:
                os.chmod(ktmp, 0o600)
            except OSError:
                pass
            _atomic_write_json(vpath, new_doc)
            os.replace(ktmp, mpath)
        finally:
            if os.path.exists(ktmp):
                try:
                    os.remove(ktmp)
                except OSError:
                    pass
        clear_cache()
        return old_kid, new_kid, len(plain_map)
