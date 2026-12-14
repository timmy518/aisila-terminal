"""중복 정의 때문에 이관되지 않은 값이 정리되지 않도록 검사한다."""
import json

from secret_vault import ENV_SECRET_KEYS
from vault_commands.env_file import assignments


def _unique_object(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            raise SystemExit("정리 중단: JSON 항목 이름이 중복되었습니다.")
        result[name] = value
    return result


def require_unambiguous(texts):
    for name in ("settings", "auth"):
        if name in texts:
            try:
                json.loads(texts[name], object_pairs_hook=_unique_object)
            except json.JSONDecodeError:
                raise SystemExit("정리 중단: JSON 형식을 확인하세요.") from None
    seen = {}
    for _, key, raw in assignments(texts.get("env", "")):
        if key in ENV_SECRET_KEYS:
            value = raw.strip("\"'").strip()
            if key in seen and seen[key] != value:
                raise SystemExit("정리 중단: 같은 환경 항목에 서로 다른 값이 있습니다.")
            seen[key] = value
