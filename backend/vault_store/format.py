"""보관함 형식과 오류."""
from datetime import datetime, timedelta, timezone

VERSION = 1
ALGORITHM = "AES-256-GCM"
NONCE_BYTES = 12
KEY_BYTES = 32
KST = timezone(timedelta(hours=9))


class VaultError(RuntimeError):
    """암호화 저장소 접근·복호화 실패 (비밀값이나 파일 원문을 담지 않는다)."""


def _now_iso():
    return datetime.now(KST).isoformat(timespec="seconds")


def _aad(name):
    return ("aisila-vault:v" + str(VERSION) + ":" + str(name)).encode("utf-8")
