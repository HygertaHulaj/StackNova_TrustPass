"""TAR identifier: urn:tar:eip155.<chainId>:<contractAddress>  (observed: address is 0x-prefixed, lowercase)."""

import re
from dataclasses import dataclass

from .exceptions import InvalidTarId

_PATTERN = re.compile(r"^urn:tar:eip155\.(?P<chain>\d+):(?P<addr>(0x)?[0-9a-fA-F]{40})$")


@dataclass(frozen=True)
class TarId:
    chain_id: int
    contract_address: str  # 0x-prefixed, lowercase

    @classmethod
    def parse(cls, value: str) -> "TarId":
        m = _PATTERN.match(value.strip())
        if not m:
            raise InvalidTarId(f"Not a TAR id: {value!r}")
        addr = m.group("addr").lower()
        return cls(chain_id=int(m.group("chain")), contract_address=addr if addr.startswith("0x") else "0x" + addr)

    def __str__(self) -> str:
        return f"urn:tar:eip155.{self.chain_id}:{self.contract_address}"
