"""Phase 2 relational model (docs/database/DATA_DICTIONARY.md). Passport/publication tables arrive in Phase 3."""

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
