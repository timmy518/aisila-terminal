"""정리할 원본과 검증할 입력을 한 번의 읽기로 고정한다."""
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, repr=False)
class Snapshot:
    path: Path
    raw: bytes

    @classmethod
    def read(cls, path):
        source = Path(path)
        if source.is_symlink() or not source.is_file():
            raise SystemExit("정리 중단: 일반 파일인지 확인하세요.")
        return cls(source, source.read_bytes())

    def text(self):
        try:
            return self.raw.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
        except UnicodeDecodeError:
            raise SystemExit("정리 중단: 원본 파일의 UTF-8 인코딩을 확인하세요.") from None

    def require_unchanged(self):
        try:
            if not self.path.is_symlink() and self.path.is_file() and self.path.read_bytes() == self.raw:
                return
        except OSError:
            pass
        raise SystemExit("정리 중단: 원본이 변경되었거나 읽을 수 없습니다. 다시 검증하세요.")
