"""통계 분석 등록."""


def register_lab(app):
    # 랩 탭(통계 분석 도구)은 lab.py에 따로 있다. 거기서 문제가 생겨도 나머지 화면은 그대로 돌게 한다
    try:
        from lab import router as lab_router
        app.include_router(lab_router, prefix="/api/mkt")
    except Exception as e:
        print(f"[lab] 랩 탭을 붙이지 못함: {type(e).__name__}: {e}")
