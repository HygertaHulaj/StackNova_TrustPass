"""TrustPass API entrypoint. Feature routers are mounted under /api/v1 (ADR-009)."""

from fastapi import FastAPI

from app.core import errors, request_id
from app.modules.health.router import router as health_router

API_PREFIX = "/api/v1"


def create_app() -> FastAPI:
    app = FastAPI(
        title="TrustPass API",
        version="0.1.0",
        summary="Digital Product Passports anchored through the Compellio Registry",
        openapi_url=f"{API_PREFIX}/openapi.json",
        docs_url=f"{API_PREFIX}/docs",
        redoc_url=None,
    )
    errors.install(app)
    request_id.install(app)
    app.include_router(health_router, prefix=API_PREFIX)
    return app


app = create_app()
