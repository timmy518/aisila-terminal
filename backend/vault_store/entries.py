"""보관함 항목 암복호화."""
import base64
import os

from cryptography.exceptions import InvalidTag

from vault_store.format import NONCE_BYTES, VaultError, _aad, _now_iso

def _encrypt_entry(aesgcm, name, value):
    nonce = os.urandom(NONCE_BYTES)
    ct = aesgcm.encrypt(nonce, value.encode("utf-8"), _aad(name))
    return {
        "n": base64.b64encode(nonce).decode("ascii"),
        "ct": base64.b64encode(ct).decode("ascii"),
        "at": _now_iso(),
    }


def _decrypt_entry(aesgcm, name, entry):
    if not isinstance(entry, dict) or "n" not in entry or "ct" not in entry:
        raise VaultError("암호화 항목 형식이 올바르지 않습니다: " + str(name))
    try:
        nonce = base64.b64decode(str(entry["n"]).encode("ascii"), validate=True)
        ct = base64.b64decode(str(entry["ct"]).encode("ascii"), validate=True)
    except Exception as e:
        raise VaultError("암호화 항목 base64가 손상됐습니다: " + str(name)) from e
    if len(nonce) != NONCE_BYTES:
        raise VaultError("Nonce 길이가 올바르지 않습니다: " + str(name))
    try:
        plain = aesgcm.decrypt(nonce, ct, _aad(name))
    except InvalidTag as e:
        raise VaultError("복호화 인증 태그 검증 실패 (마스터키 불일치 또는 위변조): " + str(name)) from e
    return plain.decode("utf-8")
