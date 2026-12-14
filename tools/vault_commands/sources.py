"""이관할 값과 출처별 항목 이름을 같은 순서로 수집한다."""
import os

from vault_commands.authentication import selected_auth
from vault_commands.env_file import selected_env
from vault_commands.paths import _auth_file, _env_file, _settings_file
from vault_commands.settings import selected_settings


def _collect_plaintext_sources():
    collected = {}
    sources = {}
    inputs = (
        ("settings", _settings_file(), selected_settings),
        ("env", _env_file(), selected_env),
        ("auth", _auth_file(), selected_auth),
    )
    for name, path, select in inputs:
        sources[name] = []
        if os.path.isfile(path):
            errors = "replace" if name == "env" else "strict"
            with open(path, "r", encoding="utf-8", errors=errors) as f:
                selected = select(f.read())
            collected.update(selected)
            sources[name].extend(selected)
    return collected, sources
