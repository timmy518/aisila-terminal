"""Mount the source library without starting any outbound activity."""


def register_public_sources(app):
    from public_sources.routes import router
    app.include_router(router)
