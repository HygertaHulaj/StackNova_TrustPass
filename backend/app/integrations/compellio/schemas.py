"""Registry response model; fields as observed in real responses (contracts/examples/compellio/)."""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class TarRecord(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    id: str
    receipt: str
    data: Any
    checksum: str
    version: int = Field(ge=1)
    sd_hashes: Any = Field(default=None, alias="_sdHashes")
