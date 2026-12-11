import uuid
from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import AfterValidator, Field, field_validator

from app.core.schema import CamelModel
from app.modules.products.schemas import _clean

JobStatus = Literal["QUEUED", "PROCESSING", "SUCCEEDED", "FAILED", "UNKNOWN"]
EventType = Literal["MANUFACTURED", "INSPECTED", "REPAIRED", "MAINTAINED", "RECYCLED"]
Description = Annotated[str | None, Field(default=None, max_length=4000), AfterValidator(_clean)]


class PublishRequest(CamelModel):
    expected_revision: int = Field(ge=1)


class RevokeRequest(CamelModel):
    reason: Annotated[str, Field(min_length=3, max_length=500), AfterValidator(_clean)] = Field(
        description="Why the passport is revoked (kept in the audit log, not in the public payload)"
    )


class PublicationJobOut(CamelModel):
    id: uuid.UUID
    status: JobStatus
    kind: Literal["CREATE", "UPDATE"]
    passport_version: int
    checksum: str
    error_code: str | None
    error_detail: str | None
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None


class VersionSummary(CamelModel):
    passport_version: int
    published_at: datetime
    checksum: str
    registry_version: int
    onchain_index: int
    draft_revision: int


class PassportInfo(CamelModel):
    public_id: str
    status: Literal["ACTIVE", "REVOKED"]
    current_version: int | None
    tar_id: str | None
    public_url: str


class PublicationState(CamelModel):
    draft_revision: int
    has_unpublished_changes: bool
    passport: PassportInfo | None
    active_job: PublicationJobOut | None
    last_job: PublicationJobOut | None
    versions: list[VersionSummary]


class LifecycleEventIn(CamelModel):
    expected_revision: int = Field(ge=1)
    type: EventType
    occurred_at: datetime
    description_en: Description = None
    description_sq: Description = None

    @field_validator("occurred_at")
    @classmethod
    def _past_with_zone(cls, v: datetime) -> datetime:
        if v.tzinfo is None:
            raise ValueError("Include a time zone (e.g. 2026-12-10T09:30:00Z)")
        if v > datetime.now(v.tzinfo):
            raise ValueError("The event cannot be in the future")
        return v


class LifecycleEventOut(CamelModel):
    id: uuid.UUID
    type: EventType
    occurred_at: datetime
    actor: str
    description_en: str | None
    description_sq: str | None
    first_published_version: int | None


# ---------------------------------------------------------------- public
class PublicVersionSummary(CamelModel):
    passport_version: int
    published_at: datetime
    checksum: str


class AnchorInfo(CamelModel):
    tar_id: str
    chain_id: int
    contract_address: str
    registry_version: int = Field(description="Version number in the Compellio Registry API")
    onchain_index: int = Field(description="0-based index in the TAR contract (can differ from registryVersion)")
    checksum: str


class PublicPassport(CamelModel):
    public_id: str
    status: Literal["ACTIVE", "REVOKED"]
    current_version: int
    passport_version: int = Field(description="The version returned in `payload`")
    is_current: bool
    published_at: datetime
    anchor: AnchorInfo
    payload: dict[str, Any] = Field(description="Exactly the anchored passport document (schema v1)")
    versions: list[PublicVersionSummary]


class VerificationOut(CamelModel):
    status: Literal["VERIFIED", "MISMATCH", "UNAVAILABLE", "NOT_REGISTERED", "INVALID_PROOF"]
    public_id: str
    passport_version: int
    tar_id: str
    chain_id: int | None
    contract_address: str | None
    onchain_index: int
    registry_version: int
    calculated_checksum: str
    blockchain_checksum: str | None
    registry_copy: Literal["MATCH", "MISMATCH", "UNAVAILABLE", "NOT_CHECKED"]
    hash_algorithm: str
    canonicalization: str
    checked_at: str
    error_code: str | None
    changed_fields: list[str] = Field(default_factory=list, description="Tamper demo: paths that differ")


class VerifyPayloadIn(CamelModel):
    version: int = Field(ge=1)
    payload: dict[str, Any]
