"""토스 오류를 요청값이 포함되지 않는 상태 코드로 바꾼다."""

# 안내나 재시도에 쓰는 코드만 남긴다. 응답 본문과 임의의 문자열은 출력하지 않는다.
_CODES = frozenset({
    "invalid_client", "access_denied", "invalid_request", "edge-blocked",
    "ip-not-allowed", "forbidden", "maintenance", "rate-limit-exceeded",
    "edge-rate-limit-exceeded", "expired-token", "invalid-token", "token-revoked",
    "server-shutdown",
})


def notice_code(value, default="unknown"):
    return value if isinstance(value, str) and value in _CODES else default


def http_notice(status, error):
    raw = error.get("code") if isinstance(error, dict) else error
    code = notice_code(raw, str(status))
    return code, f"HTTP {status}" if code == str(status) else f"HTTP {status} {code}"


def response_code(line):
    parts = line.split()
    code = parts[1] if len(parts) > 1 else ""
    return code if code.isascii() and code.isdecimal() and len(code) == 3 else "?"
