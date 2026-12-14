"""원본이 달라지면 검증하지 않은 내용으로 덮어쓰지 않는다."""
import os

from vault_commands.authentication import clean_auth
from vault_commands.checks import require_matches, require_vault
from vault_commands.input_checks import require_unambiguous
from vault_commands.env_file import clean_env
from vault_commands.settings import clean_settings
from vault_commands.snapshot import Snapshot
from vault_commands.sources import selected_values, source_paths
from vault_commands.write import _atomic_write_text


def cmd_scrub(_args):
    require_vault()
    sources = {
        name: Snapshot.read(path) for name, path in source_paths().items() if os.path.isfile(path)
    }
    texts = {name: source.text() for name, source in sources.items()}
    require_unambiguous(texts)
    collected, _ = selected_values(texts)
    require_matches(collected)

    cleaners = {"settings": clean_settings, "env": clean_env, "auth": clean_auth}
    changes = []
    for name, source in sources.items():
        change = cleaners[name](texts[name])
        if change:
            changes.append((source, *change))
    if not changes:
        print("비울 평문 키가 이미 없습니다.")
        return

    # 쓰기 전 전체 원본을 대조하고 각 파일 교체 직전에도 다시 확인한다.
    for source in sources.values():
        source.require_unchanged()
    for source, text, _ in changes:
        _atomic_write_text(source.path, text, expected=source)
    print("NAS 평문 키 비우기 완료:")
    for _, _, note in changes:
        print("  -", note)
