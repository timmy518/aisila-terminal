"""야후 시세 중계 등록."""


def register_relay(app):
    # Yahoo 실시간 시세 대신 받기: 브라우저가 Yahoo 스트림에 직접 못 붙을 때만 화면이 부른다 (yahoo_relay.py, 2026-10-27). 못 불러와도 다른 기능은 그대로
    try:
        import yahoo_relay
        app.include_router(yahoo_relay.router)
    except Exception as e:
        print(f"[yahoo_relay] 모듈 로딩 실패: {e}")
