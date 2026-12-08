from app.integrations.compellio.anchoring import anchor
from app.integrations.compellio.canonicalize import canonical_bytes
from app.integrations.compellio.verification import VerificationStatus, verify

from .fakes import FakeChain, FakeRegistry

P = {"passportId": "TP-1", "product": {"name": {"sq": "Tavolinë", "en": "Table"}}}


def _published() -> tuple[FakeChain, str]:
    chain = FakeChain()
    return chain, anchor(FakeRegistry(chain), chain, canonical_bytes(P), 31337).tar_id


def test_verified_and_key_order_independent() -> None:
    chain, tar = _published()
    reordered = {"product": {"name": {"en": "Table", "sq": "Tavolinë"}}, "passportId": "TP-1"}
    r = verify(chain, reordered, tar, 0, 31337)
    assert r.status == VerificationStatus.VERIFIED and r.blockchain_checksum == r.calculated_checksum


def test_tampered_copy_is_mismatch() -> None:
    chain, tar = _published()
    r = verify(chain, {**P, "passportId": "TP-2"}, tar, 0, 31337)
    assert r.status == VerificationStatus.MISMATCH


def test_chain_down_is_unavailable_not_mismatch() -> None:
    chain, tar = _published()
    chain.up = False
    assert verify(chain, P, tar, 0, 31337).status == VerificationStatus.UNAVAILABLE


def test_missing_version_and_missing_contract() -> None:
    chain, tar = _published()
    assert verify(chain, P, tar, 5, 31337).status == VerificationStatus.NOT_REGISTERED
    other = "urn:tar:eip155.31337:0x" + "1" * 40
    assert verify(chain, P, other, 0, 31337).error_code == "NO_CONTRACT_CODE"


def test_wrong_network_and_invalid_id() -> None:
    chain, tar = _published()
    r = verify(chain, P, tar.replace("31337", "1"), 0, 31337)
    assert (r.status, r.error_code) == (VerificationStatus.INVALID_PROOF, "WRONG_NETWORK")
    assert verify(chain, P, "garbage", 0, 31337).error_code == "INVALID_TAR_ID"
