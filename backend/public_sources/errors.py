"""Only controlled error codes and messages cross the HTTP boundary."""

TEXT = {
    "active": (409, "먼저 이 목록의 정기 갱신을 중지하세요."),
    "input": (400, "조회 항목과 입력 형식을 확인하세요."),
    "origin": (403, "터미널의 공개자료 화면에서 다시 실행하세요."),
    "missing": (404, "해당 출처나 자료를 찾지 못했습니다."),
    "disabled": (409, "사용 조건 확인 후 서버의 보관함에 해당 키를 등록하세요."),
    "locked": (403, "계약 확인과 별도 활성화가 필요합니다."),
    "limit": (429, "호출 간격이나 조회 한도에 걸렸습니다. 잠시 후 다시 시도하세요."),
    "upstream_auth": (502, "제공처가 인증을 거절했습니다. 서버 측 키와 계약을 확인하세요."),
    "unavailable": (502, "제공처에 연결하지 못했습니다. 잠시 후 다시 시도하세요."),
    "format": (502, "제공처 응답 형식이 달라 결과를 표시할 수 없습니다."),
    "storage": (503, "로컬 공개자료 보관소를 확인하세요."),
}


class SourceError(Exception):
    def __init__(self, code):
        self.code = code
        self.status, self.message = TEXT[code]
        super().__init__(code)
