"""CSRF defence in depth (ADR-007): SameSite=Strict cookie + state-changing requests must be JSON and,
when the browser sends an Origin header, it must be an allowed origin."""

from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response

from app.core.config import get_settings
from app.core.errors import problem

UNSAFE = {"POST", "PUT", "PATCH", "DELETE"}


def install(app: FastAPI) -> None:
    @app.middleware("http")
    async def origin_guard(request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        if request.method in UNSAFE and request.url.path.startswith("/api/"):
            allowed = {o.strip() for o in get_settings().allowed_origins.split(",") if o.strip()}
            origin = request.headers.get("origin")
            if origin and origin not in allowed:
                return problem(request, 403, "Origin not allowed", "", "origin_not_allowed")
            has_body = request.headers.get("content-length", "0") not in ("", "0")
            ctype = request.headers.get("content-type", "")
            if has_body and not ctype.startswith("application/json"):
                return problem(request, 415, "Content-Type must be application/json", "", "unsupported_media_type")
        return await call_next(request)
