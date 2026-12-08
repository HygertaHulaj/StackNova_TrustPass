"""Read-only access to DCAPv2 TAR contracts (ABI verified against deployed bytecode, see SMART_CONTRACTS.md).
The backend holds no signing key."""

import json
from functools import cache
from importlib import resources
from typing import Any

from web3 import Web3
from web3.exceptions import ContractLogicError

from .canonicalize import normalize_checksum
from .exceptions import ChainUnavailable


@cache
def dcapv2_abi() -> list[dict[str, Any]]:
    text = resources.files(__package__).joinpath("contracts/DCAPv2.abi.json").read_text(encoding="utf-8")
    abi: list[dict[str, Any]] = json.loads(text)
    return abi


class ChainReader:
    def __init__(self, rpc_url: str, timeout: float = 10.0) -> None:
        self._w3 = Web3(Web3.HTTPProvider(rpc_url, request_kwargs={"timeout": timeout}))

    def _call(self, fn: Any) -> Any:
        try:
            return fn()
        except ContractLogicError:
            raise
        except Exception as exc:  # noqa: BLE001 - any transport failure means the chain is unavailable
            raise ChainUnavailable(f"RPC failure: {type(exc).__name__}: {exc}") from exc

    def _contract(self, address: str) -> Any:
        return self._w3.eth.contract(address=Web3.to_checksum_address(address), abi=dcapv2_abi())

    def chain_id(self) -> int:
        return int(self._call(lambda: self._w3.eth.chain_id))

    def has_code(self, address: str) -> bool:
        code = self._call(lambda: self._w3.eth.get_code(Web3.to_checksum_address(address)))
        return len(code) > 0

    def total_versions(self, address: str) -> int:
        return int(self._call(lambda: self._contract(address).functions.totalVersions().call()))

    def checksum_at(self, address: str, index: int) -> str | None:
        """On-chain checksum (lowercase hex) at 0-based `index`; None if the version does not exist."""
        try:
            raw = self._call(lambda: self._contract(address).functions.getChecksum(index).call())
        except ContractLogicError:
            return None
        return normalize_checksum(raw)
