import uuid
from datetime import date, datetime
from typing import Any, Literal

from app.core.schema import CamelModel
from app.modules.evidence.schemas import DocumentType, Visibility


class PassportListItem(CamelModel):
    public_id: str
    status: Literal["ACTIVE", "REVOKED"]
    current_version: int
    product_id: uuid.UUID
    sku: str
    product_name: dict[str, str]
    first_published_at: datetime
    last_published_at: datetime
    tar_id: str
    public_url: str
    evidence_count: int


class EvidenceOverviewItem(CamelModel):
    id: uuid.UUID
    product_id: uuid.UUID
    sku: str
    product_name: dict[str, str]
    document_type: DocumentType
    title: str
    issuer: str
    certificate_number: str | None
    issue_date: date | None
    expiry_date: date | None
    visibility: Visibility
    content_type: str
    size_bytes: int
    sha256: str
    review_status: Literal["SELF_DECLARED"] = "SELF_DECLARED"
    first_published_version: int | None
    created_at: datetime


class AuditEntry(CamelModel):
    id: int
    created_at: datetime
    action: str
    resource_type: str
    resource_id: str | None
    actor_name: str | None
    actor_email: str | None
    details: dict[str, Any]


class AuditPage(CamelModel):
    items: list[AuditEntry]
    total: int
    page: int
    page_size: int


class MemberOut(CamelModel):
    full_name: str
    email: str
    role: str
    status: str
    joined_at: datetime


class OrganizationOut(CamelModel):
    id: uuid.UUID
    public_identifier: str
    name: str
    organization_type: str
    country_code: str
    registration_number: str | None
    website: str | None
    contact_email: str | None
    verification_status: Literal["UNVERIFIED", "VERIFIED"]
    created_at: datetime
    members: list[MemberOut]
