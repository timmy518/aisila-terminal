"""보관함 마스터키 형식 해석."""
import base64
import hashlib

from vault_store.format import KEY_BYTES, VaultError

def _key_fingerprint(key_bytes):
    return hashlib.sha256(key_bytes).hexdigest()[:16]


def _parse_master_key(raw_bytes):
    """32바이트 원시 바이너리, 64자 hex, 또는 base64(32바이트) 형식을 모두 허용한다."""
    if len(raw_bytes) == KEY_BYTES:
        return raw_bytes
    text = raw_bytes.decode("ascii", errors="strict").strip()
    if text.startswith("base64:"):
        text = text[7:].strip()
    elif text.startswith("hex:"):
        text = text[4:].strip()
        try:
            decoded = bytes.fromhex(text)
        except ValueError as e:
            raise VaultError("마스터키 hex 형식이 올바르지 않습니다") from e
        if len(decoded) != KEY_BYTES:
            raise VaultError("마스터키 길이가 32바이트가 아닙니다")
        return decoded
    if len(text) == KEY_BYTES * 2:
        try:
            return bytes.fromhex(text)
        except ValueError:
            pass
    try:
        decoded = base64.b64decode(text.encode("ascii"), validate=True)
    except Exception as e:
        raise VaultError("마스터키 형식을 해석할 수 없습니다") from e
    if len(decoded) != KEY_BYTES:
        raise VaultError("마스터키 길이가 32바이트가 아닙니다")
    return decoded
