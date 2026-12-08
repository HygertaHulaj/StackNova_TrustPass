import httpx
import pytest

from app.integrations.compellio.exceptions import (
    RegistryAmbiguousOutcome,
    RegistryNotFound,
    RegistryRejected,
    RegistryUnavailable,
)
from app.integrations.compellio.registry import RegistryClient

TAR = {
    "id": "urn:tar:eip155.31337:0x" + "a" * 40,
    "receipt": "r",
    "data": {"a": 1},
    "checksum": "0xAB",
    "version": 1,
    "_sdHashes": None,
}


def client(handler) -> RegistryClient:  # type: ignore[no-untyped-def]
    return RegistryClient("http://registry.test", transport=httpx.MockTransport(handler))


def test_create_sends_exact_bytes_and_parses() -> None:
    seen = {}

    def h(req: httpx.Request) -> httpx.Response:
        seen["body"], seen["path"] = req.content, req.url.path
        return httpx.Response(201, json=TAR)

    rec = client(h).create(b'{"a":1}')
    assert seen == {"body": b'{"a":1}', "path": "/api/v1/TAR"} and rec.version == 1 and rec.sd_hashes is None


@pytest.mark.parametrize(
    ("handler", "exc"),
    [
        (lambda r: httpx.Response(500, text="System.Exception: Contract deployment failed"), RegistryAmbiguousOutcome),
        (lambda r: httpx.Response(400, text="bad"), RegistryRejected),
        (lambda r: httpx.Response(404), RegistryNotFound),
    ],
)
def test_write_status_mapping(handler, exc) -> None:  # type: ignore[no-untyped-def]
    with pytest.raises(exc):
        client(handler).update(TAR["id"], b"{}")


def test_connect_error_is_unavailable_read_timeout_is_ambiguous() -> None:
    def refuse(r: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=r)

    def timeout(r: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("slow", request=r)

    with pytest.raises(RegistryUnavailable):
        client(refuse).create(b"{}")
    with pytest.raises(RegistryAmbiguousOutcome):
        client(timeout).create(b"{}")


def test_find_404_is_empty() -> None:
    assert client(lambda r: httpx.Response(404)).find("x") == []
