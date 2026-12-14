"""이관 중 누락될 수 있는 중복 정의와 잘못된 값 형식을 검사한다."""
import json

from secret_vault import ENV_SECRET_KEYS, SETTINGS_SECRET_KEYS
from vault_commands.env_file import assignments


def _unique_object(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            raise SystemExit("정리 중단: JSON 항목 이름이 중복되었습니다.")
        result[name] = value
    return result


def _require_text_fields(name, data):
    if not isinstance(data, dict):
        return
    keys = SETTINGS_SECRET_KEYS if name == "settings" else ("secret", "api_token")
    values = [data[key] for key in keys if key in data]
    if name == "auth" and isinstance(data.get("mail"), dict) and "pass" in data["mail"]:
        values.append(data["mail"]["pass"])
    if any(value is not None and not isinstance(value, str) for value in values):
        raise SystemExit("정리 중단: 이관 대상 값의 문자열 형식을 확인하세요.")


def require_unambiguous(texts):
    for name in ("settings", "auth"):
        if name in texts:
            try:
                data = json.loads(texts[name], object_pairs_hook=_unique_object)
                _require_text_fields(name, data)
            except json.JSONDecodeError:
                raise SystemExit("정리 중단: JSON 형식을 확인하세요.") from None
    seen = {}
    for _, key, raw in assignments(texts.get("env", "")):
        if key in ENV_SECRET_KEYS:
            value = raw.strip("\"'").strip()
            if key in seen and seen[key] != value:
                raise SystemExit("정리 중단: 같은 환경 항목에 서로 다른 값이 있습니다.")
            seen[key] = value
