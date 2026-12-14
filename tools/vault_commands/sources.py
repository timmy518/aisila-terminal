"""이관할 값과 출처별 항목 이름을 같은 순서로 수집한다."""
import os

from vault_commands.authentication import selected_auth
from vault_commands.env_file import selected_env
from vault_commands.paths import _auth_file, _env_file, _settings_file
from vault_commands.settings import selected_settings


def source_paths():
    return {"settings": _settings_file(), "env": _env_file(), "auth": _auth_file()}


def selected_values(texts):
    collected = {}
    sources = {}
    selectors = {"settings": selected_settings, "env": selected_env, "auth": selected_auth}
    for name, select in selectors.items():
        selected = select(texts[name]) if name in texts else {}
        collected.update(selected)
        sources[name] = list(selected)
    return collected, sources


def _collect_plaintext_sources():
    texts = {}
    for name, path in source_paths().items():
        if os.path.isfile(path):
            errors = "replace" if name == "env" else "strict"
            with open(path, "r", encoding="utf-8", errors=errors) as f:
                texts[name] = f.read()
    return selected_values(texts)
