"""지역별 매크로 등록."""


def register_regions(app):
    # 매크로 탭의 지역별 화면(한국·일본·중국·유럽·크립토)은 regions.py에 따로 있다
    try:
        from regions import router as regions_router
        app.include_router(regions_router, prefix="/api/mkt")
    except Exception as e:
        print(f"[regions] 지역별 매크로를 붙이지 못함: {type(e).__name__}: {e}")
