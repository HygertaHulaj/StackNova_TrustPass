"""HTTP client for the Compellio Registry (/api/v1/TAR). Endpoints and status codes verified in Phase 1.

Callers must serialise writes (one at a time, KI-06). This client never retries writes.
"""

from typing import Any

import httpx
from pydantic import ValidationError

from .exceptions import (
    RegistryAmbiguousOutcome,
    RegistryInvalidResponse,
    RegistryNotFound,
    RegistryRejected,
    RegistryUnavailable,
)
from .schemas import TarRecord

_TAR = "/api/v1/TAR"
_JSON = {"Content-Type": "application/json; charset=utf-8", "Accept": "application/json"}


class RegistryClient:
    def __init__(self, base_url: str, timeout: float = 120.0, transport: httpx.BaseTransport | None = None) -> None:
        self._http = httpx.Client(
            base_url=base_url.rstrip("/"),
            timeout=httpx.Timeout(timeout, connect=5.0),
            transport=transport,
        )

    def close(self) -> None:
        self._http.close()

    # ---- writes (canonical bytes are sent verbatim: the Registry hashes the raw body) ----
    def create(self, canonical: bytes) -> TarRecord:
        return self._write("POST", _TAR, canonical)

    def update(self, tar_id: str, canonical: bytes) -> TarRecord:
        return self._write("PUT", f"{_TAR}/{tar_id}", canonical)

    def _write(self, method: str, path: str, body: bytes) -> TarRecord:
        try:
            resp = self._http.request(method, path, content=body, headers=_JSON)
        except (httpx.ConnectError, httpx.ConnectTimeout) as exc:
            raise RegistryUnavailable(f"Registry not reachable: {exc}") from exc
        except httpx.TransportError as exc:  # timeout / dropped after sending: outcome unknown
            raise RegistryAmbiguousOutcome(f"Registry {method} outcome unknown: {type(exc).__name__}") from exc
        if resp.status_code == 404:
            raise RegistryNotFound(f"TAR not found for {method} {path}")
        if 400 <= resp.status_code < 500:
            raise RegistryRejected(resp.status_code, resp.text)
        if resp.status_code >= 500:
            # e.g. "Contract deployment failed" (CP-13b). A transaction may have been sent: treat as ambiguous.
            raise RegistryAmbiguousOutcome(
                f"Registry {method} returned HTTP {resp.status_code}",
                {"status_code": resp.status_code, "body_excerpt": resp.text[:200]},
            )
        if resp.status_code != 201:
            raise RegistryInvalidResponse(f"Expected 201, got {resp.status_code}")
        return self._parse(resp)

    # ---- reads ----
    def get(self, tar_id: str) -> TarRecord:
        return self._parse(self._read(f"{_TAR}/{tar_id}"))

    def get_version(self, tar_id: str, version: int) -> TarRecord:
        return self._parse(self._read(f"{_TAR}/version/{tar_id}:{version}"))

    def get_raw_version(self, tar_id: str, version: int) -> str:
        resp = self._read(f"{_TAR}/version/raw/{tar_id}:{version}")
        try:
            value = resp.json()
        except ValueError:
            return resp.text
        return value if isinstance(value, str) else resp.text

    def find(self, needle: str) -> list[TarRecord]:
        """Substring search over stored raw JSON. Returns one entry per version (KI-08); deduplicated by caller."""
        try:
            resp = self._http.post(f"{_TAR}/find", json={"q": needle})
        except httpx.TransportError as exc:
            raise RegistryUnavailable(str(exc)) from exc
        if resp.status_code == 404:
            return []
        if resp.status_code != 200:
            raise RegistryInvalidResponse(f"find: HTTP {resp.status_code}")
        try:
            return [TarRecord.model_validate(x) for x in resp.json()]
        except (ValueError, ValidationError) as exc:
            raise RegistryInvalidResponse(f"find: invalid body: {exc}") from exc

    def _read(self, path: str) -> httpx.Response:
        try:
            resp = self._http.get(path)
        except httpx.TransportError as exc:
            raise RegistryUnavailable(f"Registry not reachable: {exc}") from exc
        if resp.status_code == 404:
            raise RegistryNotFound(path)
        if resp.status_code != 200:
            raise RegistryInvalidResponse(f"GET {path}: HTTP {resp.status_code}")
        return resp

    @staticmethod
    def _parse(resp: httpx.Response) -> TarRecord:
        try:
            body: Any = resp.json()
            return TarRecord.model_validate(body)
        except (ValueError, ValidationError) as exc:
            raise RegistryInvalidResponse(f"Invalid TAR response: {exc}") from exc
