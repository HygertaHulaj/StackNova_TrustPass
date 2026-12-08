"""Anchored write protocol (ADR-003, verified behaviour):

1. preflight: RPC reachable and on the expected chain (reduces the KI-02 window: PUT returns 201 while chain is down)
2. T = totalVersions() before the write (0 for a new TAR)
3. send canonical bytes; require 201 and response checksum == SHA-256(canonical)
4. require totalVersions() == T + 1 and getChecksum(T) == checksum
5. return both numbers: registry_version (API) and onchain_index (= T). They can diverge (KI-07).
"""

from dataclasses import dataclass
from typing import Protocol

from .canonicalize import normalize_checksum, sha256_hex
from .exceptions import AnchoringDivergence, ChainUnavailable, InvalidTarId, RegistryAmbiguousOutcome
from .schemas import TarRecord
from .tar_id import TarId


class Registry(Protocol):
    def create(self, canonical: bytes) -> TarRecord: ...
    def update(self, tar_id: str, canonical: bytes) -> TarRecord: ...


class Chain(Protocol):
    def chain_id(self) -> int: ...
    def total_versions(self, address: str) -> int: ...
    def checksum_at(self, address: str, index: int) -> str | None: ...


@dataclass(frozen=True)
class AnchorResult:
    tar_id: str
    chain_id: int
    contract_address: str
    registry_version: int
    onchain_index: int
    checksum: str  # lowercase hex
    receipt: str


def anchor(
    registry: Registry, chain: Chain, canonical: bytes, expected_chain_id: int, tar_id: str | None = None
) -> AnchorResult:
    checksum = sha256_hex(canonical)

    # 1-2: preflight (raises ChainUnavailable BEFORE anything is written -> safe failure)
    rpc_chain = chain.chain_id()
    if rpc_chain != expected_chain_id:
        raise InvalidTarId(f"RPC is on chain {rpc_chain}, expected {expected_chain_id}")
    if tar_id is not None:
        tid = TarId.parse(tar_id)
        if tid.chain_id != expected_chain_id:
            raise InvalidTarId(f"TAR {tar_id} is on chain {tid.chain_id}, expected {expected_chain_id}")
        before = chain.total_versions(tid.contract_address)
        record = registry.update(str(tid), canonical)
    else:
        before = 0
        record = registry.create(canonical)

    ctx = {"tar_id": record.id, "registry_version": record.version, "expected_checksum": checksum}

    # 3: Registry must have hashed exactly our bytes
    if normalize_checksum(record.checksum) != checksum:
        raise AnchoringDivergence(
            "Registry checksum differs from SHA-256(JCS(payload))", {**ctx, "registry_checksum": record.checksum}
        )
    new_tid = TarId.parse(record.id)
    if new_tid.chain_id != expected_chain_id or (tar_id is not None and str(new_tid) != str(TarId.parse(tar_id))):
        raise AnchoringDivergence("Registry returned an unexpected TAR id", ctx)

    # 4: independent on-chain confirmation
    try:
        after = chain.total_versions(new_tid.contract_address)
        onchain = chain.checksum_at(new_tid.contract_address, before)
    except ChainUnavailable as exc:
        raise RegistryAmbiguousOutcome(
            "Registry accepted the write but the chain could not be read to confirm it", ctx
        ) from exc
    if after != before + 1 or onchain != checksum:
        raise AnchoringDivergence(
            "Registry reported success but the chain does not hold the checksum (KI-02)",
            {**ctx, "total_before": before, "total_after": after, "onchain_checksum": onchain},
        )

    return AnchorResult(
        tar_id=str(new_tid),
        chain_id=new_tid.chain_id,
        contract_address=new_tid.contract_address,
        registry_version=record.version,
        onchain_index=before,
        checksum=checksum,
        receipt=record.receipt,
    )
