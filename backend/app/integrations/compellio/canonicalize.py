"""RFC 8785 JSON Canonicalization Scheme + SHA-256.

The Registry hashes the *raw request bytes* (KI-01), so we always send exactly `canonical_bytes(payload)`;
then Registry checksum == on-chain checksum == SHA-256(JCS(payload)) (verified, CP-09).
"""

import hashlib
from typing import Any

import rfc8785

HASH_ALGORITHM = "SHA-256"
CANONICALIZATION = "RFC8785-JCS"


def canonical_bytes(payload: Any) -> bytes:
    return rfc8785.dumps(payload)


def sha256_hex(data: bytes) -> str:
    """Lowercase hex, no 0x prefix."""
    return hashlib.sha256(data).hexdigest()


def checksum_of(payload: Any) -> str:
    return sha256_hex(canonical_bytes(payload))


def normalize_checksum(value: str | bytes) -> str:
    """Registry returns '0x' + UPPERCASE hex; web3 returns bytes. Normalise to lowercase hex without 0x."""
    if isinstance(value, bytes | bytearray):
        return bytes(value).hex()
    v = value.strip().lower()
    return v[2:] if v.startswith("0x") else v
