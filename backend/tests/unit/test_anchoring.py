import pytest

from app.integrations.compellio.anchoring import anchor
from app.integrations.compellio.canonicalize import canonical_bytes, sha256_hex
from app.integrations.compellio.exceptions import AnchoringDivergence, ChainUnavailable, RegistryAmbiguousOutcome

from .fakes import FakeChain, FakeRegistry

V1 = canonical_bytes({"passportId": "TP-1", "v": 1})
V2 = canonical_bytes({"passportId": "TP-1", "v": 2})


@pytest.fixture
def env() -> tuple[FakeChain, FakeRegistry]:
    chain = FakeChain()
    return chain, FakeRegistry(chain)


def test_create_then_update(env: tuple[FakeChain, FakeRegistry]) -> None:
    chain, reg = env
    r1 = anchor(reg, chain, V1, 31337)
    assert (r1.registry_version, r1.onchain_index, r1.checksum) == (1, 0, sha256_hex(V1))
    r2 = anchor(reg, chain, V2, 31337, tar_id=r1.tar_id)
    assert (r2.tar_id, r2.registry_version, r2.onchain_index) == (r1.tar_id, 2, 1)


def test_chain_down_preflight_writes_nothing(env: tuple[FakeChain, FakeRegistry]) -> None:
    chain, reg = env
    r1 = anchor(reg, chain, V1, 31337)
    chain.up = False
    with pytest.raises(ChainUnavailable):
        anchor(reg, chain, V2, 31337, tar_id=r1.tar_id)
    assert reg.calls == 1


def test_silent_push_failure_is_detected_ki02(env: tuple[FakeChain, FakeRegistry]) -> None:
    chain, reg = env
    r1 = anchor(reg, chain, V1, 31337)
    chain.up = True
    original_update = reg.update

    def update_with_chain_dropping(tar_id: str, canonical: bytes):  # chain dies between preflight and write
        chain.up = False
        rec = original_update(tar_id, canonical)
        chain.up = True
        return rec

    reg.update = update_with_chain_dropping  # type: ignore[method-assign]
    with pytest.raises(AnchoringDivergence) as info:
        anchor(reg, chain, V2, 31337, tar_id=r1.tar_id)
    assert info.value.context["registry_version"] == 2 and info.value.context["total_after"] == 1


def test_version_drift_after_failure_ki07(env: tuple[FakeChain, FakeRegistry]) -> None:
    chain, reg = env
    r1 = anchor(reg, chain, V1, 31337)
    chain.up = False
    reg.update(r1.tar_id, canonical_bytes({"phantom": True}))  # registry v2 not anchored
    chain.up = True
    r3 = anchor(reg, chain, V2, 31337, tar_id=r1.tar_id)
    assert (r3.registry_version, r3.onchain_index) == (3, 1)  # stored separately, not version-1


def test_registry_checksum_mismatch(env: tuple[FakeChain, FakeRegistry]) -> None:
    chain, reg = env
    reg.tamper_checksum = True
    with pytest.raises(AnchoringDivergence):
        anchor(reg, chain, V1, 31337)


def test_chain_unreadable_after_write_is_ambiguous(env: tuple[FakeChain, FakeRegistry]) -> None:
    chain, reg = env
    r1 = anchor(reg, chain, V1, 31337)
    original = chain.total_versions
    calls = {"n": 0}

    def flaky(address: str) -> int:
        calls["n"] += 1
        if calls["n"] > 1:
            raise ChainUnavailable("dropped")
        return original(address)

    chain.total_versions = flaky  # type: ignore[method-assign]
    with pytest.raises(RegistryAmbiguousOutcome):
        anchor(reg, chain, V2, 31337, tar_id=r1.tar_id)


def test_wrong_network_refused_before_write(env: tuple[FakeChain, FakeRegistry]) -> None:
    chain, reg = env
    with pytest.raises(Exception, match="expected 1"):
        anchor(reg, chain, V1, 1)
    assert reg.calls == 0
