"""토스증권 등록."""


def register_broker(app, workers):
    # 토스증권 Open API: 열쇠 넣는 칸 · 연결 시험 · 묶음별 호출 한도 지키기 (toss.py, 2026-10-27). 시세 줄에 붙이는 것은 사용자 승인 뒤. 못 불러와도 다른 기능은 그대로
    try:
        import toss
        app.include_router(toss.router)
        toss.register_workers(workers)
    except Exception as e:
        print(f"[toss] 모듈 로딩 실패: {e}")
