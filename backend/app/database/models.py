"""Relational model (docs/database/DATABASE_DESIGN.md).

Phase 2: tenants and drafts. Phase 3: passports and publication.
"""

import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, Timestamps, UUIDPk

ROLES = ("OWNER", "EDITOR", "PUBLISHER", "VIEWER")
GRANULARITIES = ("MODEL", "BATCH", "ITEM")
PRODUCT_STATUSES = ("DRAFT", "ARCHIVED")
LANGUAGES = ("en", "sq")
JOB_STATUSES = ("QUEUED", "PROCESSING", "SUCCEEDED", "FAILED", "UNKNOWN")
ACTIVE_JOB_STATUSES = ("QUEUED", "PROCESSING", "UNKNOWN")
EVENT_TYPES = ("MANUFACTURED", "INSPECTED", "REPAIRED", "MAINTAINED", "RECYCLED")
EVIDENCE_TYPES = ("CERTIFICATE", "TEST_REPORT", "DECLARATION", "MANUAL", "OTHER")
EVIDENCE_VISIBILITY = ("PUBLIC", "PRIVATE")
EVIDENCE_CONTENT_TYPES = ("application/pdf", "image/png", "image/jpeg")


def _in(column: str, values: tuple[str, ...]) -> str:
    return f"{column} IN ({', '.join(repr(v) for v in values)})"


class User(UUIDPk, Timestamps, Base):
    __tablename__ = "users"
    __table_args__ = (CheckConstraint("email = lower(email)", name="email_normalized"),)

    email: Mapped[str] = mapped_column(String(254), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))
    is_platform_admin: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))

    memberships: Mapped[list["Membership"]] = relationship(back_populates="user")


class Organization(UUIDPk, Timestamps, Base):
    __tablename__ = "organizations"
    __table_args__ = (
        CheckConstraint("country_code ~ '^[A-Z]{2}$'", name="country_code_format"),
        CheckConstraint(_in("organization_type", ("MANUFACTURER",)), name="organization_type_valid"),
        CheckConstraint(_in("verification_status", ("UNVERIFIED", "VERIFIED")), name="verification_status_valid"),
    )

    public_identifier: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    registration_number: Mapped[str | None] = mapped_column(String(64))
    organization_type: Mapped[str] = mapped_column(String(32), nullable=False, server_default="MANUFACTURER")
    country_code: Mapped[str] = mapped_column(String(2), nullable=False)
    website: Mapped[str | None] = mapped_column(String(300))
    contact_email: Mapped[str | None] = mapped_column(String(254))
    verification_status: Mapped[str] = mapped_column(String(32), nullable=False, server_default="UNVERIFIED")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))


class Membership(UUIDPk, Base):
    __tablename__ = "memberships"
    __table_args__ = (
        UniqueConstraint("user_id", "organization_id", name="uq_memberships_user_org"),
        CheckConstraint(_in("role", ROLES), name="role_valid"),
        CheckConstraint(_in("status", ("ACTIVE", "DISABLED")), name="status_valid"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    role: Mapped[str] = mapped_column(String(16), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, server_default="ACTIVE")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    user: Mapped[User] = relationship(back_populates="memberships")
    organization: Mapped[Organization] = relationship()


class Product(UUIDPk, Timestamps, Base):
    """Editable draft data. Never shown publicly: public pages use immutable passport versions (ADR-005)."""

    __tablename__ = "products"
    __table_args__ = (
        UniqueConstraint("organization_id", "sku", name="uq_products_org_sku"),
        CheckConstraint(_in("granularity", GRANULARITIES), name="granularity_valid"),
        CheckConstraint(_in("status", PRODUCT_STATUSES), name="status_valid"),
        CheckConstraint("category_code IN ('furniture')", name="category_valid"),
        CheckConstraint("origin_country IS NULL OR origin_country ~ '^[A-Z]{2}$'", name="origin_country_format"),
        CheckConstraint("facility_country IS NULL OR facility_country ~ '^[A-Z]{2}$'", name="facility_country_fmt"),
        CheckConstraint("gtin IS NULL OR gtin ~ '^([0-9]{8}|[0-9]{12,14})$'", name="gtin_format"),
        CheckConstraint("weight_grams IS NULL OR weight_grams > 0", name="weight_positive"),
        CheckConstraint("warranty_months IS NULL OR warranty_months BETWEEN 0 AND 600", name="warranty_range"),
        CheckConstraint("spare_parts_months IS NULL OR spare_parts_months >= 0", name="spare_parts_nonneg"),
        CheckConstraint("draft_revision >= 1", name="revision_positive"),
        Index("ix_products_org_status_updated", "organization_id", "status", "updated_at"),
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id"), nullable=False)
    created_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    sku: Mapped[str] = mapped_column(String(64), nullable=False)
    gtin: Mapped[str | None] = mapped_column(String(14))
    model_name: Mapped[str | None] = mapped_column(String(200))
    category_code: Mapped[str] = mapped_column(String(32), nullable=False, server_default="furniture")
    schema_version: Mapped[str] = mapped_column(String(16), nullable=False, server_default="1.0.0")
    granularity: Mapped[str] = mapped_column(String(8), nullable=False, server_default="ITEM")
    batch_number: Mapped[str | None] = mapped_column(String(64))
    serial_number: Mapped[str | None] = mapped_column(String(64))
    origin_country: Mapped[str | None] = mapped_column(String(2))
    manufactured_on: Mapped[date | None] = mapped_column(Date)
    facility_name: Mapped[str | None] = mapped_column(String(200))
    facility_city: Mapped[str | None] = mapped_column(String(100))
    facility_country: Mapped[str | None] = mapped_column(String(2))
    weight_grams: Mapped[int | None] = mapped_column(Integer)
    warranty_months: Mapped[int | None] = mapped_column(Integer)
    spare_parts_months: Mapped[int | None] = mapped_column(Integer)
    attributes: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, server_default=text("'{}'::jsonb"))
    draft_revision: Mapped[int] = mapped_column(Integer, nullable=False, server_default="1")
    status: Mapped[str] = mapped_column(String(16), nullable=False, server_default="DRAFT")

    materials: Mapped[list["ProductMaterial"]] = relationship(
        back_populates="product", order_by="ProductMaterial.position", cascade="all, delete-orphan"
    )
    translations: Mapped[list["ProductTranslation"]] = relationship(
        back_populates="product", cascade="all, delete-orphan"
    )
    passport: Mapped["Passport | None"] = relationship(back_populates="product", uselist=False)


class ProductMaterial(UUIDPk, Base):
    __tablename__ = "product_materials"
    __table_args__ = (
        UniqueConstraint("product_id", "position", name="uq_product_materials_position"),
        CheckConstraint("percentage_basis_points BETWEEN 1 AND 10000", name="percentage_range"),
        CheckConstraint(
            "recycled_basis_points IS NULL OR recycled_basis_points BETWEEN 0 AND 10000", name="recycled_range"
        ),
        CheckConstraint("origin_country IS NULL OR origin_country ~ '^[A-Z]{2}$'", name="origin_country_format"),
    )

    product_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    material_name: Mapped[str] = mapped_column(String(120), nullable=False)
    material_code: Mapped[str | None] = mapped_column(String(64))
    percentage_basis_points: Mapped[int] = mapped_column(Integer, nullable=False)
    recycled_basis_points: Mapped[int | None] = mapped_column(Integer)
    origin_country: Mapped[str | None] = mapped_column(String(2))

    product: Mapped[Product] = relationship(back_populates="materials")


class ProductTranslation(Base):
    __tablename__ = "product_translations"
    __table_args__ = (CheckConstraint(_in("language", LANGUAGES), name="language_valid"),)

    product_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), primary_key=True)
    language: Mapped[str] = mapped_column(String(2), primary_key=True)
    product_name: Mapped[str | None] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text)
    care_instructions: Mapped[str | None] = mapped_column(Text)
    repair_instructions: Mapped[str | None] = mapped_column(Text)
    recycling_instructions: Mapped[str | None] = mapped_column(Text)

    product: Mapped[Product] = relationship(back_populates="translations")


class AuditLog(Base):
    """Append-only. Never store passwords, tokens or keys in metadata."""

    __tablename__ = "audit_logs"
    __table_args__ = (Index("ix_audit_logs_org_created", "organization_id", "created_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    organization_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("organizations.id"))
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(32), nullable=False)
    resource_id: Mapped[str | None] = mapped_column(String(64))
    details: Mapped[dict[str, Any]] = mapped_column(
        "metadata", JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    request_id: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class LifecycleEvent(UUIDPk, Base):
    """Draft-side event; copied into every later published version. Never edited once published."""

    __tablename__ = "lifecycle_events"
    __table_args__ = (
        CheckConstraint(_in("event_type", EVENT_TYPES), name="event_type_valid"),
        Index("ix_lifecycle_events_product_occurred", "product_id", "occurred_at"),
    )

    product_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id"), nullable=False)
    event_type: Mapped[str] = mapped_column(String(16), nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    actor: Mapped[str] = mapped_column(String(200), nullable=False)
    description_en: Mapped[str | None] = mapped_column(Text)
    description_sq: Mapped[str | None] = mapped_column(Text)
    created_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    first_published_version: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class EvidenceDocument(UUIDPk, Base):
    """Supporting document (certificate, test report...) attached to a product draft.

    The file itself is never anchored: only its SHA-256 and public metadata go into the passport payload
    (`complianceEvidence`, PUBLIC documents only). Review status is always SELF_DECLARED in the PoC: uploading
    a certificate never means it was checked with its issuer.
    """

    __tablename__ = "evidence_documents"
    __table_args__ = (
        CheckConstraint(_in("document_type", EVIDENCE_TYPES), name="document_type_valid"),
        CheckConstraint(_in("visibility", EVIDENCE_VISIBILITY), name="visibility_valid"),
        CheckConstraint(_in("content_type", EVIDENCE_CONTENT_TYPES), name="content_type_valid"),
        CheckConstraint("sha256 ~ '^[0-9a-f]{64}$'", name="sha256_format"),
        CheckConstraint("size_bytes > 0", name="size_positive"),
        CheckConstraint("expiry_date IS NULL OR issue_date IS NULL OR expiry_date >= issue_date", name="dates_order"),
        UniqueConstraint("product_id", "sha256", name="uq_evidence_documents_product_sha256"),
        Index("ix_evidence_documents_product_id", "product_id"),
    )

    product_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id"), nullable=False)
    document_type: Mapped[str] = mapped_column(String(16), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    issuer: Mapped[str] = mapped_column(String(200), nullable=False)
    certificate_number: Mapped[str | None] = mapped_column(String(100))
    issue_date: Mapped[date | None] = mapped_column(Date)
    expiry_date: Mapped[date | None] = mapped_column(Date)
    visibility: Mapped[str] = mapped_column(String(8), nullable=False, server_default="PUBLIC")
    file_name: Mapped[str] = mapped_column(String(200), nullable=False)
    content_type: Mapped[str] = mapped_column(String(32), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    content: Mapped[bytes] = mapped_column(LargeBinary, nullable=False, deferred=True)
    created_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    first_published_version: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class Passport(UUIDPk, Timestamps, Base):
    """One passport per product (ADR-004). Created by the first publish request; public once a version exists."""

    __tablename__ = "passports"
    __table_args__ = (
        CheckConstraint("public_id ~ '^TP-[0-9A-HJKMNP-TV-Z]{10}$'", name="public_id_format"),
        CheckConstraint(_in("status", ("ACTIVE", "REVOKED")), name="status_valid"),
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id"), nullable=False)
    product_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("products.id"), nullable=False, unique=True)
    public_id: Mapped[str] = mapped_column(String(13), nullable=False, unique=True)
    tar_id: Mapped[str | None] = mapped_column(String(100), unique=True)
    current_version: Mapped[int | None] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(16), nullable=False, server_default="ACTIVE")

    product: Mapped[Product] = relationship(back_populates="passport")
    versions: Mapped[list["PassportVersion"]] = relationship(
        back_populates="passport", order_by="PassportVersion.passport_version"
    )


class PassportVersion(UUIDPk, Base):
    """Insert-only (ADR-005, enforced by trigger). Holds exactly the bytes that were anchored."""

    __tablename__ = "passport_versions"
    __table_args__ = (
        UniqueConstraint("passport_id", "passport_version", name="uq_passport_versions_number"),
        CheckConstraint("checksum ~ '^[0-9a-f]{64}$'", name="checksum_format"),
        CheckConstraint("onchain_index >= 0", name="onchain_index_nonnegative"),
    )

    passport_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("passports.id"), nullable=False)
    passport_version: Mapped[int] = mapped_column(Integer, nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    canonical_payload: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    checksum: Mapped[str] = mapped_column(String(64), nullable=False)
    tar_id: Mapped[str] = mapped_column(String(100), nullable=False)
    chain_id: Mapped[int] = mapped_column(Integer, nullable=False)
    contract_address: Mapped[str] = mapped_column(String(42), nullable=False)
    registry_version: Mapped[int] = mapped_column(Integer, nullable=False)
    onchain_index: Mapped[int] = mapped_column(Integer, nullable=False)
    registry_receipt: Mapped[str | None] = mapped_column(Text)
    publication_job_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("publication_jobs.id"), nullable=False, unique=True
    )
    draft_revision: Mapped[int] = mapped_column(Integer, nullable=False)
    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    passport: Mapped[Passport] = relationship(back_populates="versions")


class PublicationJob(UUIDPk, Base):
    """One publish attempt. Its id is the payload's publicationId (reconciliation nonce, ADR-006)."""

    __tablename__ = "publication_jobs"
    __table_args__ = (
        CheckConstraint(_in("status", JOB_STATUSES), name="status_valid"),
        CheckConstraint(_in("kind", ("CREATE", "UPDATE")), name="kind_valid"),
        Index(
            "uq_publication_jobs_one_active",
            "passport_id",
            unique=True,
            postgresql_where=text(f"status IN ({', '.join(repr(v) for v in ACTIVE_JOB_STATUSES)})"),
        ),
        Index("ix_publication_jobs_status_created", "status", "created_at"),
    )

    passport_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("passports.id"), nullable=False)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id"), nullable=False)
    requested_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    kind: Mapped[str] = mapped_column(String(8), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, server_default="QUEUED")
    passport_version: Mapped[int] = mapped_column(Integer, nullable=False)
    draft_revision: Mapped[int] = mapped_column(Integer, nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    canonical_payload: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    checksum: Mapped[str] = mapped_column(String(64), nullable=False)
    error_code: Mapped[str | None] = mapped_column(String(64))
    error_detail: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
