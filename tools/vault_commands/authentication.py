"""로그인 파일의 비밀 항목과 유지할 사용자 정보를 구분한다."""
import json


def selected_auth(text):
    data = json.loads(text)
    if not isinstance(data, dict):
        return {}
    selected = {}
    for key in ("secret", "api_token"):
        value = str(data.get(key) or "").strip()
        if value:
            selected["auth." + key] = value
    mail = data.get("mail")
    if isinstance(mail, dict):
        password = str(mail.get("pass") or "").strip()
        if password:
            selected["auth.mail_pass"] = password
    return selected


def clean_auth(text):
    data = json.loads(text)
    if not isinstance(data, dict):
        return None
    removed = []
    for name in ("secret", "api_token"):
        if name in data:
            del data[name]
            removed.append(name)
    mail = data.get("mail")
    if isinstance(mail, dict) and "pass" in mail:
        del mail["pass"]
        removed.append("mail.pass")
    if not removed:
        return None
    return (
        json.dumps(data, ensure_ascii=False, indent=1) + "\n",
        f"auth.json ({', '.join(removed)} 제거, user 해시 유지)",
    )
