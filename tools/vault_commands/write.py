"""정리한 내용을 같은 디렉터리의 임시 파일에 쓴 뒤 교체한다."""
import os
from pathlib import Path
import stat
import tempfile


def _atomic_write_text(path, text, *, expected=None):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent, delete=False
        ) as stream:
            tmp = stream.name
            stream.write(text)
            stream.flush()
            if os.name == "posix" and path.is_file():
                os.fchmod(stream.fileno(), stat.S_IMODE(path.stat().st_mode) & 0o777)
            os.fsync(stream.fileno())
        if expected is not None:
            expected.require_unchanged()
        os.replace(tmp, path)
        tmp = None
    finally:
        if tmp is not None:
            Path(tmp).unlink(missing_ok=True)
