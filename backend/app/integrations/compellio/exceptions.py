"""Integration errors. The split between *unavailable* (request never reached the Registry, safe to retry)
and *ambiguous* (the Registry may have written) is what drives FAILED vs UNKNOWN publication jobs (ADR-006)."""

from typing import Any


class CompellioError(Exception):
    code = "COMPELLIO_ERROR"

    def __init__(self, message: str = "", context: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.context: dict[str, Any] = context or {}


class RegistryUnavailable(CompellioError):
    """Connection could not be established; the request was not processed. Safe to retry."""

    code = "REGISTRY_UNAVAILABLE"


class RegistryAmbiguousOutcome(CompellioError):
    """Request may have been processed (timeout after send, 5xx, connection dropped). Never auto-retry."""

    code = "REGISTRY_AMBIGUOUS_OUTCOME"


class RegistryRejected(CompellioError):
    """4xx: the Registry refused the request; nothing was written."""

    code = "REGISTRY_REJECTED"

    def __init__(self, status_code: int, body: str) -> None:
        super().__init__(f"Registry rejected request: HTTP {status_code}: {body[:200]}", {"status_code": status_code})
        self.status_code = status_code


class RegistryNotFound(CompellioError):
    code = "REGISTRY_NOT_FOUND"


class RegistryInvalidResponse(CompellioError):
    code = "REGISTRY_INVALID_RESPONSE"


class ChainUnavailable(CompellioError):
    code = "CHAIN_UNAVAILABLE"


class AnchoringDivergence(CompellioError):
    """Registry reported success but the chain does not hold the expected checksum (KI-02)."""

    code = "REGISTRY_ONCHAIN_DIVERGENCE"


class InvalidTarId(CompellioError):
    code = "INVALID_TAR_ID"
