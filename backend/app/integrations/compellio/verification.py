"""Independent verification: SHA-256(JCS(payload)) vs getChecksum(onchain_index) read directly over RPC."""

from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any, Protocol

from .anchoring import Chain
from .canonicalize import CANONICALIZATION, HASH_ALGORITHM, canonical_bytes, sha256_hex
from .exceptions import ChainUnavailable, InvalidTarId
from .tar_id import TarId


class VerificationStatus(StrEnum):
    VERIFIED = "VERIFIED"
    MISMATCH = "MISMATCH"
    UNAVAILABLE = "UNAVAILABLE"
    NOT_REGISTERED = "NOT_REGISTERED"
    INVALID_PROOF = "INVALID_PROOF"


class ChainWithCode(Chain, Protocol):
    def has_code(self, address: str) -> bool: ...


@dataclass
class VerificationResult:
    status: VerificationStatus
    tar_id: str
    onchain_index: int
    calculated_checksum: str
    blockchain_checksum: str | None = None
    chain_id: int | None = None
    contract_address: str | None = None
    hash_algorithm: str = HASH_ALGORITHM
    canonicalization: str = CANONICALIZATION
    checked_at: str = field(default_factory=lambda: datetime.now(UTC).isoformat())
    error_code: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def verify(
    chain: ChainWithCode, payload: Any, tar_id: str, onchain_index: int, expected_chain_id: int
) -> VerificationResult:
    calculated = sha256_hex(canonical_bytes(payload))
    result = VerificationResult(
        status=VerificationStatus.INVALID_PROOF,
        tar_id=tar_id,
        onchain_index=onchain_index,
        calculated_checksum=calculated,
    )
    try:
        tid = TarId.parse(tar_id)
    except InvalidTarId:
        result.error_code = "INVALID_TAR_ID"
        return result
    result.chain_id, result.contract_address = tid.chain_id, tid.contract_address
    if tid.chain_id != expected_chain_id:
        result.error_code = "WRONG_NETWORK"
        return result
    try:
        if chain.chain_id() != expected_chain_id:
            result.error_code = "RPC_WRONG_NETWORK"
            return result
        if not chain.has_code(tid.contract_address):
            result.status, result.error_code = VerificationStatus.NOT_REGISTERED, "NO_CONTRACT_CODE"
            return result
        onchain = chain.checksum_at(tid.contract_address, onchain_index)
    except ChainUnavailable:
        result.status, result.error_code = VerificationStatus.UNAVAILABLE, "CHAIN_UNAVAILABLE"
        return result
    except Exception:  # noqa: BLE001 - e.g. address without a DCAPv2 ABI (decoding failure)
        result.error_code = "NOT_A_TAR_CONTRACT"
        return result
    if onchain is None:
        result.status, result.error_code = VerificationStatus.NOT_REGISTERED, "VERSION_NOT_ON_CHAIN"
        return result
    result.blockchain_checksum = onchain
    result.status = VerificationStatus.VERIFIED if onchain == calculated else VerificationStatus.MISMATCH
    return result
