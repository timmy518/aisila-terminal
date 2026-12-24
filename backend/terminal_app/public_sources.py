"""Mount the source library without starting any outbound activity."""


def register_public_sources(app, workers):
    from public_sources.routes import router
    from public_sources.refresh import run
    app.include_router(router)
    workers.add("public-source-refresh", run)
