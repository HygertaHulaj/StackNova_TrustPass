import re
import uuid
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response

_VALID = re.compile(r"^[A-Za-z0-9-]{8,64}$")


def install(app: FastAPI) -> None:
    @app.middleware("http")
    async def request_id(request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        incoming = request.headers.get("X-Request-ID", "")
        request.state.request_id = incoming if _VALID.match(incoming) else uuid.uuid4().hex
        response = await call_next(request)
        response.headers["X-Request-ID"] = request.state.request_id
        return response
