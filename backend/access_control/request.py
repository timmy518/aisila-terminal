"""로그인 요청 경로 정보."""

def who(request):
    """잠금의 기준이 되는 주소. X-Forwarded-For의 앞쪽은 방문자가 지어 보낼 수 있으므로, 우리 쪽 문지기(역방향 프록시)가 덧붙인 마지막 값을 쓴다"""
    hops = [p.strip() for p in (request.headers.get("x-forwarded-for") or "").split(",") if p.strip()]
    return hops[-1] if hops else (request.client.host if request.client else "?")


def secure(request): return (request.headers.get("x-forwarded-proto") or request.url.scheme) == "https"
