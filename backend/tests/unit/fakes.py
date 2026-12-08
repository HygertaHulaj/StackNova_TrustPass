"""In-memory fakes for unit tests ONLY. They model behaviour observed in Phase 1, including the
KI-02 'silent push failure'. Never used on the application or demo path."""

import hashlib
import uuid

from app.integrations.compellio.exceptions import ChainUnavailable, RegistryAmbiguousOutcome, RegistryNotFound
from app.integrations.compellio.schemas import TarRecord

ADDR = "0x5fbdb2315678afecb367f032d93f642f64180aa3"


class FakeChain:
    def __init__(self, chain_id: int = 31337) -> None:
        self.id = chain_id
        self.up = True
        self.contracts: dict[str, list[str]] = {}

    def _check(self) -> None:
        if not self.up:
            raise ChainUnavailable("down")

    def chain_id(self) -> int:
        self._check()
        return self.id

    def has_code(self, address: str) -> bool:
        self._check()
        return address in self.contracts

    def total_versions(self, address: str) -> int:
        self._check()
        return len(self.contracts.get(address, []))

    def checksum_at(self, address: str, index: int) -> str | None:
        self._check()
        versions = self.contracts.get(address, [])
        return versions[index] if 0 <= index < len(versions) else None


class FakeRegistry:
    """Mimics dcap-web v0.0.9: hashes raw bytes; PUT records a version even when the chain push fails."""

    def __init__(self, chain: FakeChain) -> None:
        self.chain = chain
        self.versions: dict[str, int] = {}
        self.calls = 0
        self.tamper_checksum = False
        self.drop_push = False  # KI-02 while the chain is "up": the push is silently lost
        self.lose_response = False  # write succeeds, then the connection drops (ambiguous)
        self.fail_before_write = False  # e.g. 5xx before doing anything (still ambiguous to the caller)
        self.raw: dict[tuple[str, int], bytes] = {}

    def _rec(self, tar_id: str, body: bytes, version: int) -> TarRecord:
        digest = hashlib.sha256(body + (b"x" if self.tamper_checksum else b"")).hexdigest().upper()
        return TarRecord(id=tar_id, receipt=str(uuid.uuid4()), data={}, checksum="0x" + digest, version=version)

    def create(self, canonical: bytes) -> TarRecord:
        self.calls += 1
        addr = ADDR if ADDR not in self.chain.contracts else "0x" + uuid.uuid4().hex[:40].ljust(40, "0")
        self.chain._check()
        if self.fail_before_write:
            raise RegistryAmbiguousOutcome("Registry POST returned HTTP 500")
        self.chain.contracts[addr] = [hashlib.sha256(canonical).hexdigest()]
        tar_id = f"urn:tar:eip155.{self.chain.id}:{addr}"
        self.versions[tar_id] = 1
        self.raw[(tar_id, 1)] = canonical
        if self.lose_response:
            raise RegistryAmbiguousOutcome("Registry POST outcome unknown: ReadTimeout")
        return self._rec(tar_id, canonical, 1)

    def update(self, tar_id: str, canonical: bytes) -> TarRecord:
        self.calls += 1
        if tar_id not in self.versions:
            raise RegistryNotFound(tar_id)
        addr = tar_id.split(":")[-1]
        if self.fail_before_write:
            raise RegistryAmbiguousOutcome("Registry PUT returned HTTP 500")
        if self.chain.up and not self.drop_push:  # KI-02: failure swallowed, version still recorded
            self.chain.contracts[addr].append(hashlib.sha256(canonical).hexdigest())
        self.versions[tar_id] += 1
        self.raw[(tar_id, self.versions[tar_id])] = canonical
        if self.lose_response:
            raise RegistryAmbiguousOutcome("Registry PUT outcome unknown: ReadTimeout")
        return self._rec(tar_id, canonical, self.versions[tar_id])

    def get_raw_version(self, tar_id: str, version: int) -> str:
        if (tar_id, version) not in self.raw:
            raise RegistryNotFound(tar_id)
        return self.raw[(tar_id, version)].decode("utf-8")

    def find(self, needle: str) -> list[TarRecord]:
        """Like /TAR/find: one entry per matching version (KI-08 duplicates included)."""
        return [self._rec(t, body, v) for (t, v), body in self.raw.items() if needle.encode() in body]
