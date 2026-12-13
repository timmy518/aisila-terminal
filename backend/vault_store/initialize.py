"""보관함 초기 키 생성."""
import base64
import os
import threading

from vault_store.cache import clear_cache
from vault_store.format import KEY_BYTES, VaultError
from vault_store.keys import _key_fingerprint
from vault_store.paths import master_key_path

def init_master_key(path=None, overwrite=False):
    """새 AES-256(32바이트) 마스터키 파일을 생성한다. 키 원문은 반환하지 않고 지문(key_id)만 돌려준다."""
    target = path or master_key_path()
    if os.path.exists(target) and not overwrite:
        raise VaultError("마스터키 파일이 이미 있습니다 (덮어쓰지 않음)")
    parent = os.path.dirname(os.path.abspath(target))
    os.makedirs(parent, exist_ok=True)
    raw_key = os.urandom(KEY_BYTES)
    encoded = (base64.b64encode(raw_key).decode("ascii") + "\n").encode("ascii")
    tmp = f"{target}.tmp.{os.getpid()}.{threading.get_ident()}"
    try:
        with open(tmp, "wb") as f:
            f.write(encoded)
            f.flush()
            os.fsync(f.fileno())
        try:
            os.chmod(tmp, 0o600)
        except OSError:
            pass
        os.replace(tmp, target)
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass
    clear_cache()
    return _key_fingerprint(raw_key)
