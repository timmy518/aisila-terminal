"""Wire optional APIs independently so one unavailable data source cannot hide the rest."""

from terminal_app.market import register_market
from terminal_app.lab import register_lab
from terminal_app.regions import register_regions
from terminal_app.atlas import register_atlas
from terminal_app.relay import register_relay
from terminal_app.broker import register_broker


def install(app, workers):
    register_market(app, workers)

    register_lab(app)

    register_regions(app)

    register_atlas(app)

    register_relay(app)

    register_broker(app, workers)

    # 한국 시장 지도 (kr_map.py, 2026-10-28): 코스피 200·코스닥 150 (운용사 ETF 구성 종목 — 못 받으면 시가총액 근사) — 토스 섹터·시가총액 + 네이버 실시간 + Yahoo 일봉. /api/mkt/kmap. 못 불러와도 다른 기능은 그대로
    try:
        import kr_map
        app.include_router(kr_map.router)
    except Exception as e:
        print(f"[kr_map] 모듈 로딩 실패: {e}")
