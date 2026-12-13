"""토스 연결 안내."""
import socket

from broker.config import DDNS_KEY, conf

def public_ip():
    """허용 IP 안내에 붙일 NAS 공인 IP — settings.json 의 nas_ddns(NAS 주소)를 풀어서. 비었거나 못 풀면 빈 글"""
    host = conf(DDNS_KEY)
    if not host: return ""
    try: return socket.gethostbyname(host)
    except (OSError, UnicodeError): return ""


def hint(status, code, desc=""):
    """오류 → 사용자가 할 일 한 줄"""
    if code == "edge-blocked" and status == 403: return "앞단에서 막힌 요청입니다 — 열쇠 칸에 발급받은 값이 아닌 다른 글이 들어가지 않았는지 확인하세요"
    if code in ("ip-not-allowed", "access_denied") or (status == 403 and code != "forbidden"):
        ip = public_ip()
        return f"허용 IP 미등록일 가능성이 큽니다: 토스증권 WTS 설정 > Open API > 허용 IP 관리에 NAS 공인 IP{f' {ip}' if ip else ''} 를 등록하세요 (PC와 같은 IP)"
    if code == "invalid_client": return "client_id·client_secret 이 맞지 않습니다 — WTS 화면의 복사 단추로 다시 넣으세요"
    if code == "invalid_request": return "요청 형식 문제 — 열쇠 칸이 비었는지 확인하세요"
    if code == "token-revoked": return "다른 곳에서 같은 열쇠로 토큰을 새로 받았습니다 — PC·다른 프로그램에서 같은 열쇠를 쓰지 마세요 (토큰은 클라이언트당 1개)"
    if code in ("rate-limit-exceeded", "edge-rate-limit-exceeded"): return "호출 한도를 넘었습니다 — 잠시 멈췄다가 이어서 부릅니다"
    if code == "maintenance": return "토스증권 시스템 점검 중"
    return ""
