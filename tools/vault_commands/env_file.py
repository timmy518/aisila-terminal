"""환경 파일의 주석과 일반 설정을 유지한다."""
import io

from secret_vault import ENV_SECRET_KEYS


def assignments(text):
    for line in io.StringIO(text):
        stripped = line.strip()
        if stripped and not stripped.startswith("#") and "=" in stripped:
            key, value = stripped.split("=", 1)
            yield line, key.strip(), value.strip()
        else:
            yield line, "", ""


def _parse_env(text):
    out = {}
    for _, name, value in assignments(text):
        if name:
            out[name] = value.strip("\"'")
    return out


def selected_env(text):
    data = _parse_env(text)
    return {name: data[name].strip() for name in sorted(ENV_SECRET_KEYS) if data.get(name, "").strip()}


def clean_env(text):
    lines = []
    changed = 0
    for line, name, value in assignments(text):
        if name in ENV_SECRET_KEYS and value:
            line = f"{name}=\n"
            changed += 1
        lines.append(line)
    if changed:
        return "".join(lines), f".env ({changed}개 키 비움)"
    return None
