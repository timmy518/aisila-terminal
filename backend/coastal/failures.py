"""조위 자료 제공자의 인증값과 요청 주소가 상태 응답에 섞이지 않게 한다."""


class TideError(RuntimeError):
    """관측 모듈에서 만든 안내 문구. 외부 응답 본문을 넣지 않는다."""


def problem(error):
    if isinstance(error, TideError):
        return str(error)[:120]
    return f"조위 자료 처리 실패 ({type(error).__name__})"
