"""Factories for the real Registry and chain clients (overridden with fakes in unit tests only)."""

from collections.abc import Iterator

from app.core.config import get_settings
from app.integrations.compellio.blockchain import ChainReader
from app.integrations.compellio.registry import RegistryClient


def get_registry() -> Iterator[RegistryClient]:
    s = get_settings()
    client = RegistryClient(s.registry_url, timeout=s.registry_timeout_seconds)
    try:
        yield client
    finally:
        client.close()


def get_chain() -> ChainReader:
    s = get_settings()
    return ChainReader(s.blockchain_rpc_url, timeout=s.blockchain_timeout_seconds)
