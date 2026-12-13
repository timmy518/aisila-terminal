"""계정 알림 메일 전송."""
import smtplib
from email.message import EmailMessage

from access_control.mail_config import mail_conf
from access_control.mail_errors import refused

def send_mail(subject, text):
    c = mail_conf()
    if not c["user"] or not c["pass"]: return "메일 설정이 아직 없습니다. 로그인한 뒤 계정 관리에서 메일 설정을 먼저 해 주세요"
    msg = EmailMessage(); msg["Subject"], msg["From"], msg["To"] = subject, c["user"], c["to"]; msg.set_content(text)
    try:
        if c["port"] == 465:  # 처음부터 암호화한 연결
            with smtplib.SMTP_SSL(c["host"], c["port"], timeout=25) as smtp: smtp.login(c["user"], c["pass"]); smtp.send_message(msg)
        else:
            with smtplib.SMTP(c["host"], c["port"], timeout=25) as smtp: smtp.starttls(); smtp.login(c["user"], c["pass"]); smtp.send_message(msg)
    except smtplib.SMTPAuthenticationError as e: return refused(c, e)
    except Exception as e: return f"메일을 보내지 못했습니다 ({type(e).__name__}). 메일 서버 {c['host']}:{c['port']} 에 닿지 못했거나 거절당했습니다"
    return ""
