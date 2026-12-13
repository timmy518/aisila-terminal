"""Recover the previous encrypted document on a failed master file replacement."""
import os
import tempfile
from contextlib import suppress

from vault_store.atomic import _atomic_write_json
from vault_store.format import VaultError


def replace_pair(vpath, document, staged_master, mpath):
    """Keep an encrypted rollback copy next to the vault until both files are installed.

    The two filesystem replacements are separate operations. If interrupted, the
    encrypted backup can be matched to the previous master without storing plaintext.
    """
    parent = os.path.dirname(os.path.abspath(vpath))
    backup = tempfile.NamedTemporaryFile(
        mode="wb", dir=parent, prefix=".vault-rotate-", suffix=".bak", delete=False
    )
    preserve = False
    try:
        with backup, open(vpath, "rb") as current:
            backup.write(current.read())
            backup.flush()
            os.fsync(backup.fileno())
        # An unexpected interruption after this point should retain the backup.
        preserve = True
        try:
            _atomic_write_json(vpath, document)
        except OSError:
            preserve = False
            raise
        try:
            os.replace(staged_master, mpath)
        except OSError:
            try:
                os.replace(backup.name, vpath)
            except OSError as exc:
                raise VaultError(
                    "마스터키 교체와 보관함 복원 모두 실패했습니다. "
                    "기존 키와 보관함 폴더의 암호화 사본(.vault-rotate-*.bak)을 보존하세요."
                ) from exc
            raise
        preserve = False
    finally:
        if not preserve:
            with suppress(OSError):
                os.remove(backup.name)
