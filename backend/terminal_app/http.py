"""공통 HTTP 응답 압축과 교차 출처 요청 정책."""
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware


def configure_http(app):
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,  # 로그인 쿠키를 다른 사이트의 요청에 실어 보내지 못하게 (2026-10-14 사이트 전체 로그인과 함께)
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.add_middleware(GZipMiddleware, minimum_size=1000)  # 뉴스 목록처럼 큰 응답은 압축해서 보낸다
