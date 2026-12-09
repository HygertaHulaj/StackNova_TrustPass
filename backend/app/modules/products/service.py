"""Product draft logic: tenant-scoped loading, optimistic locking and publication readiness."""

import json
import uuid
from datetime import date
from functools import cache
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.errors import ApiError
from app.database.models import Product, ProductMaterial, ProductTranslation

from .schemas import MaterialIn, MaterialOut, ProductOut, Readiness, ReadinessIssue, TranslationIn, TranslationOut

_SCHEMAS = Path(__file__).resolve().parents[4] / "contracts" / "schemas"


@cache
def furniture_validator() -> Draft202012Validator:
    return Draft202012Validator(json.loads((_SCHEMAS / "furniture-v1.schema.json").read_text(encoding="utf-8")))


def not_found() -> ApiError:
    return ApiError(404, "Product not found", "", "product_not_found")


def load(db: Session, org_id: uuid.UUID, product_id: uuid.UUID, *, for_update: bool = False) -> Product:
    """Always filters by organization: another tenant's product is indistinguishable from a missing one (404)."""
    stmt = select(Product).where(Product.id == product_id, Product.organization_id == org_id)
    stmt = (
        stmt.with_for_update()
        if for_update
        else stmt.options(selectinload(Product.materials), selectinload(Product.translations))
    )
    product = db.scalar(stmt)
    if product is None:
        raise not_found()
    return product


def check_editable(product: Product, expected_revision: int) -> None:
    if product.status != "DRAFT":
        raise ApiError(409, "Archived products cannot be edited", "", "product_archived")
    if product.draft_revision != expected_revision:
        raise ApiError(
            409,
            "This product was changed by someone else",
            "Reload and apply your changes again.",
            "revision_conflict",
            currentRevision=product.draft_revision,
        )


def bump(product: Product) -> None:
    product.draft_revision += 1


def set_materials(product: Product, materials: list[MaterialIn], db: Session | None = None) -> None:
    """Replace the whole composition. Old rows are deleted (flushed) first so (product, position) stays unique."""
    product.materials.clear()
    if db is not None:
        db.flush()
    for i, m in enumerate(materials):
        product.materials.append(
            ProductMaterial(
                position=i,
                material_name=m.material_name,
                material_code=m.material_code,
                percentage_basis_points=m.percentage_basis_points,
                recycled_basis_points=m.recycled_basis_points,
                origin_country=m.origin_country,
            )
        )


def set_translation(product: Product, language: str, t: TranslationIn) -> None:
    row = next((x for x in product.translations if x.language == language), None)
    if row is None:
        row = ProductTranslation(language=language)
        product.translations.append(row)
    for field in ("product_name", "description", "care_instructions", "repair_instructions", "recycling_instructions"):
        setattr(row, field, getattr(t, field))


def composition_total(product: Product) -> int:
    return sum(m.percentage_basis_points for m in product.materials)


def to_out(product: Product) -> ProductOut:
    return ProductOut(
        id=product.id,
        sku=product.sku,
        gtin=product.gtin,
        model_name=product.model_name,
        granularity=product.granularity,  # type: ignore[arg-type]  # DB CHECK constraint guarantees the literal
        batch_number=product.batch_number,
        serial_number=product.serial_number,
        origin_country=product.origin_country,
        manufactured_on=product.manufactured_on,
        facility_name=product.facility_name,
        facility_city=product.facility_city,
        facility_country=product.facility_country,
        weight_grams=product.weight_grams,
        warranty_months=product.warranty_months,
        spare_parts_months=product.spare_parts_months,
        attributes=product.attributes or {},
        category_code=product.category_code,
        schema_version=product.schema_version,
        status=product.status,  # type: ignore[arg-type]
        draft_revision=product.draft_revision,
        materials=[
            MaterialOut.model_validate({**_material_dict(m), "position": m.position}) for m in product.materials
        ],
        translations=[
            TranslationOut(
                language=t.language,  # type: ignore[arg-type]
                product_name=t.product_name,
                description=t.description,
                care_instructions=t.care_instructions,
                repair_instructions=t.repair_instructions,
                recycling_instructions=t.recycling_instructions,
            )
            for t in sorted(product.translations, key=lambda x: x.language)
        ],
        composition_total_basis_points=composition_total(product),
        created_at=product.created_at,
        updated_at=product.updated_at,
    )


def _material_dict(m: ProductMaterial) -> dict[str, Any]:
    return {
        "material_name": m.material_name,
        "material_code": m.material_code,
        "percentage_basis_points": m.percentage_basis_points,
        "recycled_basis_points": m.recycled_basis_points,
        "origin_country": m.origin_country,
    }


def readiness(product: Product) -> Readiness:
    """Everything the public passport needs (passport-v1 schema + rules enforced in code)."""
    issues: list[ReadinessIssue] = []

    def need(cond: bool, field: str, code: str, message: str) -> None:
        if not cond:
            issues.append(ReadinessIssue(field=field, code=code, message=message))

    tr = {t.language: t for t in product.translations}
    need(product.status == "DRAFT", "status", "ARCHIVED", "Archived products cannot be published")
    need(
        any(t.product_name for t in tr.values()),
        "translations.productName",
        "NAME_MISSING",
        "Add a product name in Albanian or English",
    )
    need(product.origin_country is not None, "originCountry", "ORIGIN_MISSING", "Add the country of origin")
    need(
        all([product.facility_name, product.facility_city, product.facility_country]),
        "facility",
        "FACILITY_MISSING",
        "Add the manufacturing facility name, city and country",
    )
    need(product.weight_grams is not None, "weightGrams", "WEIGHT_MISSING", "Add the product weight")
    need(product.warranty_months is not None, "warrantyMonths", "WARRANTY_MISSING", "Add the warranty period")
    if product.granularity == "ITEM":
        need(bool(product.serial_number), "serialNumber", "SERIAL_REQUIRED", "Item passports need a serial number")
    if product.granularity == "BATCH":
        need(bool(product.batch_number), "batchNumber", "BATCH_REQUIRED", "Batch passports need a batch number")
    need(
        product.manufactured_on is None or product.manufactured_on <= date.today(),
        "manufacturedOn",
        "DATE_IN_FUTURE",
        "Manufacturing date cannot be in the future",
    )
    need(len(product.materials) > 0, "materials", "COMPOSITION_EMPTY", "Add at least one material")
    need(
        not product.materials or composition_total(product) == 10000,
        "materials",
        "COMPOSITION_NOT_100",
        f"Materials must add up to exactly 100 % (now {composition_total(product) / 100:g} %)",
    )
    need(
        any(t.repair_instructions for t in tr.values()),
        "translations.repairInstructions",
        "REPAIR_MISSING",
        "Add repair instructions",
    )
    need(
        any(t.recycling_instructions for t in tr.values()),
        "translations.recyclingInstructions",
        "RECYCLING_MISSING",
        "Add recycling instructions",
    )
    errors = sorted(furniture_validator().iter_errors(product.attributes or {}), key=lambda e: list(e.path))
    for e in errors[:5]:
        path = ".".join(str(p) for p in e.path)
        issues.append(
            ReadinessIssue(
                field=f"attributes{'.' + path if path else ''}", code="ATTRIBUTES_INVALID", message=e.message
            )
        )
    return Readiness(ready=not issues, issues=issues)
