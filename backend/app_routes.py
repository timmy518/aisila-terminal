"""Wire optional APIs independently so one unavailable data source cannot hide the rest."""


def install(app, workers):
    # 시장 대시보드 API. 여기서 오류가 나도 현금흐름 기능은 그대로 동작하도록 분리
    try:
        from market import router as market_router
        app.include_router(market_router)
        import market_jobs
        market_jobs.register(workers)
    except Exception as e:
        print(f"[market] 모듈 로딩 실패: {e}")

    # 랩 탭(통계 분석 도구)은 lab.py에 따로 있다. 거기서 문제가 생겨도 나머지 화면은 그대로 돌게 한다
    try:
        from lab import router as lab_router
        app.include_router(lab_router, prefix="/api/mkt")
    except Exception as e:
        print(f"[lab] 랩 탭을 붙이지 못함: {type(e).__name__}: {e}")

    # 매크로 탭의 지역별 화면(한국·일본·중국·유럽·크립토)은 regions.py에 따로 있다
    try:
        from regions import router as regions_router
        app.include_router(regions_router, prefix="/api/mkt")
    except Exception as e:
        print(f"[regions] 지역별 매크로를 붙이지 못함: {type(e).__name__}: {e}")

    # 관제 탭(실시간 모니터링 지도)은 atlas.py에 따로 있다
    try:
        from atlas import router as atlas_router
        app.include_router(atlas_router, prefix="/api/mkt")
    except Exception as e:
        print(f"[atlas] 관제 탭을 붙이지 못함: {type(e).__name__}: {e}")

    # Yahoo 실시간 시세 대신 받기: 브라우저가 Yahoo 스트림에 직접 못 붙을 때만 화면이 부른다 (yahoo_relay.py, 2026-10-27). 못 불러와도 다른 기능은 그대로
    try:
        import yahoo_relay
        app.include_router(yahoo_relay.router)
    except Exception as e:
        print(f"[yahoo_relay] 모듈 로딩 실패: {e}")

    # 토스증권 Open API: 열쇠 넣는 칸 · 연결 시험 · 묶음별 호출 한도 지키기 (toss.py, 2026-10-27). 시세 줄에 붙이는 것은 사용자 승인 뒤. 못 불러와도 다른 기능은 그대로
    try:
        import toss
        app.include_router(toss.router)
        toss.register_workers(workers)
    except Exception as e:
        print(f"[toss] 모듈 로딩 실패: {e}")

    # 한국 시장 지도 (kr_map.py, 2026-10-28): 코스피 200·코스닥 150 (운용사 ETF 구성 종목 — 못 받으면 시가총액 근사) — 토스 섹터·시가총액 + 네이버 실시간 + Yahoo 일봉. /api/mkt/kmap. 못 불러와도 다른 기능은 그대로
    try:
        import kr_map
        app.include_router(kr_map.router)
    except Exception as e:
        print(f"[kr_map] 모듈 로딩 실패: {e}")
