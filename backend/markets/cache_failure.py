"""Describe cache failures without copying URLs or service response bodies."""
from requests.exceptions import Timeout, RequestException


# Only fixed messages emitted by local providers can be shown verbatim.
_LOCAL = frozenset({
    "FRED 점검 중", "FRED가 자료 대신 웹페이지를 돌려줌", "국채 금리 자료 부족",
    "경제지표를 받지 못함", "유동성 자료 부족", "침체 지표를 받지 못함",
    "선물 가격으로 금리 경로를 계산하지 못함", "구성 종목 없음", "섹터 시세 없음",
    "네이버 국내 시세 응답 종목 없음", "Yahoo 응답 종목 없음", "장중 자료 부족",
    "종목 뉴스 없음", "OpenDART 인증키를 사용할 수 없습니다", "OpenDART 연결 실패",
    "sec_contact 미설정", "SEC 접속을 쉬는 중", "금리 자료 부족", "시세를 받지 못함",
})


def cache_failure(exc):
    if isinstance(exc, (Timeout, TimeoutError)):
        return "자료 요청 시간 초과"
    if isinstance(exc, RequestException):
        code = getattr(exc.response, "status_code", None)
        if type(code) is int and 400 <= code <= 599:
            return f"HTTP {code}"
        return "자료 요청 실패"
    if isinstance(exc, RuntimeError) and len(exc.args) == 1:
        text = exc.args[0]
        if type(text) is str and text in _LOCAL:
            return text
    if isinstance(exc, (ValueError, TypeError, KeyError)):
        return "응답 형식 오류"
    if isinstance(exc, OSError):
        return "자료 연결 실패"
    return "자료 갱신 실패"
