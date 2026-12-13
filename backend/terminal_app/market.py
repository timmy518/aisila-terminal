"""시장 대시보드 등록."""


def register_market(app, workers):
    # 시장 대시보드 API. 여기서 오류가 나도 현금흐름 기능은 그대로 동작하도록 분리
    try:
        from market import router as market_router
        app.include_router(market_router)
        import market_jobs
        market_jobs.register(workers)
    except Exception as e:
        print(f"[market] 모듈 로딩 실패: {e}")
