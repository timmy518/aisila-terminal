"""명령행에서 확인을 마친 평문 항목만 비운다."""
import os

from vault_commands.authentication import clean_auth
from vault_commands.checks import require_matches, require_vault
from vault_commands.env_file import clean_env
from vault_commands.paths import _auth_file, _env_file, _settings_file
from vault_commands.settings import clean_settings
from vault_commands.sources import _collect_plaintext_sources
from vault_commands.write import _atomic_write_text


def cmd_scrub(_args):
    require_vault()
    collected, _ = _collect_plaintext_sources()
    require_matches(collected)

    cleaned = []
    inputs = (
        (_settings_file(), clean_settings),
        (_env_file(), clean_env),
        (_auth_file(), clean_auth),
    )
    for path, clean in inputs:
        if os.path.isfile(path):
            errors = "replace" if clean is clean_env else "strict"
            with open(path, "r", encoding="utf-8", errors=errors) as f:
                change = clean(f.read())
            if change:
                _atomic_write_text(path, change[0])
                cleaned.append(change[1])
    if cleaned:
        print("NAS 평문 키 비우기 완료:")
        for note in cleaned:
            print("  -", note)
    else:
        print("비울 평문 키가 이미 없습니다.")
