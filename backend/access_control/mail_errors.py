"""계정 메일 안내와 주소 가리기."""

def refused(c, e):
    """메일 서버가 로그인을 거절했을 때: 서버의 답(번호와 짧은 글)과 그 메일에 맞는 도움말. 비밀번호는 싣지 않는다"""
    raw = e.smtp_error if isinstance(e.smtp_error, bytes) else str(e.smtp_error or "").encode("utf-8", "replace")
    said = " ".join(raw.decode("ascii", "replace").split())[:160]
    head = f"메일 서버가 로그인을 받아 주지 않았습니다 (서버의 답: {e.smtp_code} {said})."
    if c["host"] == "smtp.gmail.com":
        if e.smtp_code == 534 or "Application-specific" in said: return head + " 구글이 앱 비밀번호를 요구합니다 — 평소 구글 비밀번호가 아니라 앱 비밀번호 16자리를 넣어 주세요."
        return head + " 보내는 주소와 앱 비밀번호가 맞지 않습니다. 앱 비밀번호는 보내는 주소와 같은 구글 계정에서 만든 것이어야 하고, 만들 때 한 번만 보여 줍니다 — 헷갈리면 새로 만들어 넣어 보세요."
    if c["host"] == "smtp.naver.com": return head + " 네이버 메일 → 환경설정 → POP3/IMAP 설정에서 'IMAP/SMTP 사용'을 '사용함'으로 바꾸고, 2단계 인증을 쓰면 애플리케이션 비밀번호를 넣어 주세요."
    return head + " 보내는 주소와 앱 비밀번호(또는 메일 비밀번호)를 확인해 주세요."


def masked(addr):
    name, _, host = addr.partition("@")
    return (name[:2] + "*" * max(1, len(name) - 2) + "@" + host) if host else ""
