"""REAL Compellio integration tests. Require the Registry + chain (infrastructure/compellio/upstream).
Run: pytest -m compellio   (REGISTRY_URL / BLOCKCHAIN_RPC_URL default to the upstream host ports)."""

import os
import uuid

import pytest

from app.integrations.compellio.anchoring import anchor
from app.integrations.compellio.blockchain import ChainReader
from app.integrations.compellio.canonicalize import canonical_bytes
from app.integrations.compellio.registry import RegistryClient
from app.integrations.compellio.verification import VerificationStatus, verify

pytestmark = pytest.mark.compellio
CHAIN_ID = int(os.environ.get("BLOCKCHAIN_CHAIN_ID", "31337"))


@pytest.fixture(scope="module")
def registry() -> RegistryClient:
    return RegistryClient(os.environ.get("REGISTRY_URL", "http://localhost:6060"))


@pytest.fixture(scope="module")
def chain() -> ChainReader:
    return ChainReader(os.environ.get("BLOCKCHAIN_RPC_URL", "http://localhost:8545"))


def test_full_lifecycle(registry: RegistryClient, chain: ChainReader) -> None:
    pid = f"TP-IT-{uuid.uuid4().hex[:8]}"
    v1 = {
        "passportId": pid,
        "product": {"name": {"sq": "Karrige lisi (sintetike)", "en": "Oak chair (synthetic)"}},
        "composition": [{"material": "Oak", "percentageBasisPoints": 10000}],
        "lifecycleEvents": [],
    }
    r1 = anchor(registry, chain, canonical_bytes(v1), CHAIN_ID)
    assert r1.registry_version == 1 and r1.onchain_index == 0

    v2 = {**v1, "lifecycleEvents": [{"type": "REPAIRED", "occurredAt": "2026-12-08T10:00:00Z"}]}
    r2 = anchor(registry, chain, canonical_bytes(v2), CHAIN_ID, tar_id=r1.tar_id)
    assert r2.tar_id == r1.tar_id and r2.onchain_index == 1

    # both versions verify; the Registry's stored copies verify too
    assert verify(chain, v1, r1.tar_id, 0, CHAIN_ID).status == VerificationStatus.VERIFIED
    assert verify(chain, v2, r1.tar_id, 1, CHAIN_ID).status == VerificationStatus.VERIFIED
    stored_v1 = registry.get_version(r1.tar_id, r1.registry_version).data
    assert verify(chain, stored_v1, r1.tar_id, 0, CHAIN_ID).status == VerificationStatus.VERIFIED
    assert registry.get_raw_version(r1.tar_id, 1) == canonical_bytes(v1).decode()

    # tampering in memory is detected; the registered record is untouched
    tampered = {**v1, "composition": [{"material": "Pine", "percentageBasisPoints": 10000}]}
    assert verify(chain, tampered, r1.tar_id, 0, CHAIN_ID).status == VerificationStatus.MISMATCH
    assert verify(chain, v1, r1.tar_id, 0, 1).error_code == "WRONG_NETWORK"
    assert verify(chain, v1, r1.tar_id, 5, CHAIN_ID).status == VerificationStatus.NOT_REGISTERED

    # reconciliation lookup by unique passportId
    assert r1.tar_id in {t.id for t in registry.find(pid)}


def test_unreachable_rpc_is_unavailable() -> None:
    dead = ChainReader("http://127.0.0.1:1", timeout=2)
    r = verify(dead, {"a": 1}, "urn:tar:eip155.31337:0x" + "a" * 40, 0, CHAIN_ID)
    assert r.status == VerificationStatus.UNAVAILABLE
