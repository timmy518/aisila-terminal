"""설정 파일에서 대상 값만 골라내고 일반 설정을 보존한다."""
import json

from secret_vault import SETTINGS_SECRET_KEYS


def selected_settings(text):
    data = json.loads(text)
    selected = {}
    if isinstance(data, dict):
        for key in sorted(SETTINGS_SECRET_KEYS):
            value = str(data.get(key) or "").strip()
            if value:
                selected[key] = value
    return selected


def clean_settings(text):
    data = json.loads(text)
    if not isinstance(data, dict):
        return None
    removed = SETTINGS_SECRET_KEYS.intersection(data)
    if not removed:
        return None
    for name in removed:
        del data[name]
    return (
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        f"settings.json ({len(removed)}개 키 제거, 일반 설정 유지)",
    )
