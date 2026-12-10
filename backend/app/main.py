"""TrustPass API entrypoint. Feature routers are mounted under /api/v1 (ADR-009)."""

from fastapi import FastAPI

from app.core import errors, origin_guard, request_id
from app.modules.auth.router import router as auth_router
from app.modules.evidence.router import router as evidence_router
from app.modules.health.router import router as health_router
from app.modules.passports.public_router import router as public_router
from app.modules.passports.router import router as publication_router
from app.modules.products.router import router as products_router
from app.modules.workspace.router import router as workspace_router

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
    origin_guard.install(app)
    request_id.install(app)  # installed last = runs first, so every response carries X-Request-ID
    app.include_router(health_router, prefix=API_PREFIX)
    app.include_router(auth_router, prefix=API_PREFIX)
    app.include_router(products_router, prefix=API_PREFIX)
    app.include_router(publication_router, prefix=API_PREFIX)
    app.include_router(evidence_router, prefix=API_PREFIX)
    app.include_router(workspace_router, prefix=API_PREFIX)
    app.include_router(public_router, prefix=API_PREFIX)
    return app


app = create_app()
