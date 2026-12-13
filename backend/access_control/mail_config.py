"""계정 메일 설정 선택."""
import secret_vault
from access_control.account_file import load
from access_control.policy import SMTP_OF
from access_control.secrets import setting

def mail_conf():
    """메일 설정. 계정 관리 화면에서 넣은 것(auth.json 의 mail + 볼트의 auth.mail_pass)이 먼저, 없으면 볼트·settings.json 의 mail_*"""
    m = load().get("mail") or {}
    screen = bool(str(m.get("user") or "").strip())  # 화면에서 넣은 것이 있으면 그것만 쓴다 (settings.json 의 값과 섞지 않는다 — 받을 주소를 비운 것이 옛 주소로 가면 안 된다)
    pick = lambda key, old: str(m.get(key) or "").strip() if screen else setting(old)
    user, raw = pick("user", "mail_user"), {"to": pick("to", "mail_to"), "host": pick("host", "mail_smtp_host"), "port": pick("port", "mail_smtp_port")}
    host, port = SMTP_OF.get(user.rpartition("@")[2].lower(), ("smtp.gmail.com", 587))
    try: port = int(raw["port"] or port)
    except ValueError: pass
    mp = secret_vault.get_secret("auth.mail_pass") if screen else setting("mail_pass")
    return {"user": user, "pass": mp, "to": raw["to"] or user, "host": raw["host"] or host, "port": port, "raw": raw}
