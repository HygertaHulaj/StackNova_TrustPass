"""Builds the public passport payload (contracts/schemas/passport-v1.schema.json) from a product draft.

Rules (docs/architecture/PASSPORT_SCHEMA.md): optional values are omitted (never null), integers only,
composition keeps manufacturer order, lifecycle events sorted by (occurredAt, eventId), UTC second precision.
"""

import json
import secrets
import uuid
from collections.abc import Iterable
from datetime import UTC, datetime
from functools import cache
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from app.database.models import LifecycleEvent, Organization, Product

_SCHEMAS = Path(__file__).resolve().parents[4] / "contracts" / "schemas"
_CROCKFORD = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"


@cache
def passport_validator() -> Draft202012Validator:
    return Draft202012Validator(json.loads((_SCHEMAS / "passport-v1.schema.json").read_text(encoding="utf-8")))


def new_public_id() -> str:
    return "TP-" + "".join(secrets.choice(_CROCKFORD) for _ in range(10))


def utc_stamp(value: datetime) -> str:
    return value.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _localized(**by_lang: str | None) -> dict[str, str] | None:
    out = {lang: text for lang, text in by_lang.items() if text}
    return out or None


def _put(target: dict[str, Any], key: str, value: Any) -> None:
    if value is not None and value != {} and value != "":
        target[key] = value


def build_payload(
    *,
    product: Product,
    organization: Organization,
    events: Iterable[LifecycleEvent],
    public_id: str,
    passport_version: int,
    publication_id: uuid.UUID,
    published_at: datetime,
    previous_checksum: str | None,
    evidence: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    tr = {t.language: t for t in product.translations}

    def text(field: str) -> dict[str, str] | None:
        return _localized(**{lang: getattr(t, field) for lang, t in tr.items()})

    prod: dict[str, Any] = {"sku": product.sku, "category": product.category_code}
    _put(prod, "gtin", product.gtin)
    _put(prod, "modelName", product.model_name)
    _put(prod, "batchNumber", product.batch_number)
    _put(prod, "serialNumber", product.serial_number)
    _put(prod, "name", text("product_name"))
    _put(prod, "description", text("description"))
    _put(prod, "originCountry", product.origin_country)
    _put(prod, "manufacturedOn", product.manufactured_on.isoformat() if product.manufactured_on else None)
    _put(prod, "weightGrams", product.weight_grams)
    _put(prod, "warrantyMonths", product.warranty_months)
    _put(prod, "categoryAttributes", product.attributes or None)

    manufacturer: dict[str, Any] = {
        "identifier": organization.public_identifier,
        "name": organization.name,
        "countryCode": organization.country_code,
        "facility": {
            "name": product.facility_name,
            "city": product.facility_city,
            "countryCode": product.facility_country,
        },
    }
    _put(manufacturer, "website", organization.website)

    composition = []
    for m in product.materials:  # relationship is ordered by position = manufacturer order
        row: dict[str, Any] = {"material": m.material_name, "percentageBasisPoints": m.percentage_basis_points}
        _put(row, "materialCode", m.material_code)
        _put(row, "recycledContentBasisPoints", m.recycled_basis_points)
        _put(row, "originCountry", m.origin_country)
        composition.append(row)

    circularity: dict[str, Any] = {}
    _put(circularity, "careInstructions", text("care_instructions"))
    _put(circularity, "repairInstructions", text("repair_instructions"))
    _put(circularity, "recyclingInstructions", text("recycling_instructions"))
    _put(circularity, "sparePartsAvailableMonths", product.spare_parts_months)

    lifecycle = []
    for e in events:
        ev: dict[str, Any] = {
            "eventId": str(e.id),
            "type": e.event_type,
            "occurredAt": utc_stamp(e.occurred_at),
            "actor": e.actor,
        }
        _put(ev, "description", _localized(en=e.description_en, sq=e.description_sq))
        lifecycle.append(ev)
    lifecycle.sort(key=lambda x: (x["occurredAt"], x["eventId"]))

    payload: dict[str, Any] = {
        "schemaVersion": product.schema_version,
        "type": "DigitalProductPassport",
        "passportId": public_id,
        "passportVersion": passport_version,
        "publicationId": str(publication_id),
        "publishedAt": utc_stamp(published_at),
        "granularity": product.granularity,
        "status": "ACTIVE",
        "product": prod,
        "manufacturer": manufacturer,
        "composition": composition,
        "circularity": circularity,
        "complianceEvidence": evidence or [],
        "lifecycleEvents": lifecycle,
    }
    _put(payload, "previousChecksum", previous_checksum)
    return payload


def schema_errors(payload: dict[str, Any]) -> list[str]:
    errors = sorted(passport_validator().iter_errors(payload), key=lambda e: list(e.path))
    out = [f"{'.'.join(str(p) for p in e.path) or '(root)'}: {e.message}" for e in errors[:10]]
    if sum(c["percentageBasisPoints"] for c in payload.get("composition", [])) != 10000:
        out.append("composition: percentages must total exactly 10000 basis points")
    return out
