import unicodedata
import uuid
from datetime import date, datetime
from typing import Annotated, Any, Literal

from pydantic import AfterValidator, Field, field_validator

from app.core.schema import CamelModel

Language = Literal["en", "sq"]
Granularity = Literal["MODEL", "BATCH", "ITEM"]
CountryCode = Annotated[str, Field(pattern=r"^[A-Z]{2}$", examples=["XK"])]


def _clean(v: str | None) -> str | None:
    """NFC-normalise and trim user text (PASSPORT_SCHEMA.md); empty becomes None."""
    if v is None:
        return None
    v = unicodedata.normalize("NFC", v).strip()
    return v or None


def _text(max_len: int) -> Any:
    return Annotated[str | None, Field(default=None, max_length=max_len), AfterValidator(_clean)]


class TranslationIn(CamelModel):
    product_name: _text(200) = None  # type: ignore[valid-type]
    description: _text(4000) = None  # type: ignore[valid-type]
    care_instructions: _text(4000) = None  # type: ignore[valid-type]
    repair_instructions: _text(4000) = None  # type: ignore[valid-type]
    recycling_instructions: _text(4000) = None  # type: ignore[valid-type]


class TranslationPut(TranslationIn):
    expected_revision: int = Field(ge=1)


class TranslationOut(TranslationIn):
    language: Language


class MaterialIn(CamelModel):
    material_name: Annotated[str, Field(min_length=1, max_length=120), AfterValidator(_clean)]
    material_code: _text(64) = None  # type: ignore[valid-type]
    percentage_basis_points: int = Field(ge=1, le=10000, description="10000 = 100 %")
    recycled_basis_points: int | None = Field(
        default=None, ge=0, le=10000, description="Share of this material that is recycled; omit if unknown"
    )
    origin_country: CountryCode | None = None


class MaterialOut(MaterialIn):
    position: int


def _composition_not_over_100(materials: list[MaterialIn] | None) -> list[MaterialIn] | None:
    if materials is not None and sum(m.percentage_basis_points for m in materials) > 10000:
        raise ValueError("Material percentages exceed 100 % (10000 basis points)")
    return materials


Materials = Annotated[list[MaterialIn], Field(max_length=30), AfterValidator(_composition_not_over_100)]


class MaterialsPut(CamelModel):
    expected_revision: int = Field(ge=1)
    materials: Materials


class ProductFields(CamelModel):
    gtin: Annotated[str | None, Field(default=None, pattern=r"^([0-9]{8}|[0-9]{12,14})$")] = None
    model_name: _text(200) = None  # type: ignore[valid-type]
    granularity: Granularity = "ITEM"
    batch_number: _text(64) = None  # type: ignore[valid-type]
    serial_number: _text(64) = None  # type: ignore[valid-type]
    origin_country: CountryCode | None = None
    manufactured_on: date | None = None
    facility_name: _text(200) = None  # type: ignore[valid-type]
    facility_city: _text(100) = None  # type: ignore[valid-type]
    facility_country: CountryCode | None = None
    weight_grams: int | None = Field(default=None, ge=1, le=10_000_000)
    warranty_months: int | None = Field(default=None, ge=0, le=600)
    spare_parts_months: int | None = Field(default=None, ge=0, le=600)
    attributes: dict[str, Any] | None = Field(default=None, description="Category attributes (furniture-v1 schema)")

    @field_validator("manufactured_on")
    @classmethod
    def _not_future(cls, v: date | None) -> date | None:
        if v is not None and v > date.today():
            raise ValueError("Manufacturing date cannot be in the future")
        return v


class ProductCreate(ProductFields):
    sku: Annotated[str, Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9][A-Za-z0-9._\-/]*$")]
    translations: dict[Language, TranslationIn] = Field(default_factory=dict)
    materials: Materials = Field(default_factory=list)


class ProductUpdate(ProductFields):
    """PATCH: only fields present in the body change; explicit null clears a field."""

    expected_revision: int = Field(ge=1, description="Must equal the current draftRevision (optimistic locking)")
    sku: Annotated[
        str | None, Field(default=None, min_length=1, max_length=64, pattern=r"^[A-Za-z0-9][A-Za-z0-9._\-/]*$")
    ] = None
    granularity: Granularity | None = None  # type: ignore[assignment]


class ProductOut(ProductFields):
    id: uuid.UUID
    sku: str
    category_code: str
    schema_version: str
    status: Literal["DRAFT", "ARCHIVED"]
    draft_revision: int
    attributes: dict[str, Any]
    materials: list[MaterialOut]
    translations: list[TranslationOut]
    composition_total_basis_points: int
    created_at: datetime
    updated_at: datetime


class ProductSummary(CamelModel):
    id: uuid.UUID
    sku: str
    name: dict[str, str]
    granularity: Granularity
    status: Literal["DRAFT", "ARCHIVED"]
    draft_revision: int
    composition_total_basis_points: int
    updated_at: datetime
    published_version: int | None = None
    public_id: str | None = None


class ProductPage(CamelModel):
    items: list[ProductSummary]
    total: int
    page: int
    page_size: int


class ReadinessIssue(CamelModel):
    field: str
    code: str
    message: str


class Readiness(CamelModel):
    ready: bool
    issues: list[ReadinessIssue]


class DashboardSummary(CamelModel):
    total_products: int
    draft_products: int
    archived_products: int
    drafts_ready_to_publish: int
