"""관제 지도 등록."""


def register_atlas(app):
    # 관제 탭(실시간 모니터링 지도)은 atlas.py에 따로 있다
    try:
        from atlas import router as atlas_router
        app.include_router(atlas_router, prefix="/api/mkt")
    except Exception as e:
        print(f"[atlas] 관제 탭을 붙이지 못함: {type(e).__name__}: {e}")
