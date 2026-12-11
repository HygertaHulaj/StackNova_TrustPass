"""Idempotent synthetic demo data (docs/database/SEED_DATA.md). Never real manufacturers or people.

Usage:  python -m app.scripts.seed          (password read from SEED_DEMO_PASSWORD; never printed)
"""

import sys
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.database.models import Membership, Organization, Product, ProductMaterial, ProductTranslation, User
from app.database.session import get_sessionmaker

DOMAIN = "demo-furniture.example"  # RFC 2606 reserved domain: cannot receive mail
ORGS = [
    ("ORG-DEMO-01", "Demo Furniture Workshop (synthetic)"),
    ("ORG-DEMO-02", "Second Demo Manufacturer (synthetic)"),
    # Clean organisation for the demo video; its products are created through the API by app.scripts.demo_showcase
    ("ORG-DEMO-03", "Demo Woodworks Prishtina (synthetic)"),
]
USERS = [  # email local part, full name, org identifier, role
    ("owner", "Demo Owner", "ORG-DEMO-01", "OWNER"),
    ("editor", "Demo Editor", "ORG-DEMO-01", "EDITOR"),
    ("viewer", "Demo Viewer", "ORG-DEMO-01", "VIEWER"),
    ("owner2", "Second Demo Owner", "ORG-DEMO-02", "OWNER"),
    ("demo", "Demo Workshop Manager", "ORG-DEMO-03", "OWNER"),
]
DEMO_SKU = "DEMO-CHAIR-001"


def seed(db: Session, password: str) -> dict[str, int]:
    created = {"organizations": 0, "users": 0, "memberships": 0, "products": 0}
    orgs: dict[str, Organization] = {}
    for ident, name in ORGS:
        org = db.scalar(select(Organization).where(Organization.public_identifier == ident))
        if org is None:
            org = Organization(
                public_identifier=ident,
                name=name,
                country_code="XK",
                organization_type="MANUFACTURER",
                verification_status="UNVERIFIED",
            )
            db.add(org)
            db.flush()
            created["organizations"] += 1
        orgs[ident] = org
    pw_hash = hash_password(password)
    users: dict[str, User] = {}
    for local, full_name, ident, role in USERS:
        email = f"{local}@{DOMAIN}"
        user = db.scalar(select(User).where(User.email == email))
        if user is None:
            user = User(email=email, full_name=full_name, password_hash=pw_hash)
            db.add(user)
            db.flush()
            created["users"] += 1
        users[local] = user
        org = orgs[ident]
        if (
            db.scalar(select(Membership).where(Membership.user_id == user.id, Membership.organization_id == org.id))
            is None
        ):
            db.add(Membership(user_id=user.id, organization_id=org.id, role=role, status="ACTIVE"))
            created["memberships"] += 1
    org = orgs["ORG-DEMO-01"]
    if db.scalar(select(Product).where(Product.organization_id == org.id, Product.sku == DEMO_SKU)) is None:
        p = Product(
            organization_id=org.id,
            created_by=users["owner"].id,
            sku=DEMO_SKU,
            model_name="Demo Oak Chair",
            granularity="ITEM",
            serial_number="DEMO-0001",
            origin_country="XK",
            manufactured_on=date(2026, 11, 2),
            facility_name="Demo Workshop Hall A",
            facility_city="Prishtina",
            facility_country="XK",
            weight_grams=6500,
            warranty_months=24,
            spare_parts_months=60,
            attributes={
                "furnitureType": "CHAIR",
                "dimensionsMm": {"width": 450, "depth": 520, "height": 880},
                "woodSpecies": ["Quercus robur"],
                "disassemblable": True,
            },
            draft_revision=1,
            status="DRAFT",
        )
        p.materials = [
            ProductMaterial(position=0, material_name="Solid oak", percentage_basis_points=8500, origin_country="XK"),
            ProductMaterial(position=1, material_name="Steel fittings", percentage_basis_points=1000),
            ProductMaterial(position=2, material_name="Water-based lacquer", percentage_basis_points=500),
        ]
        p.translations = [
            ProductTranslation(
                language="en",
                product_name="Oak dining chair (demo)",
                repair_instructions="Tighten the screws once a year; replace worn felt pads.",
                recycling_instructions="Separate the steel fittings; the oak is untreated wood.",
            ),
            ProductTranslation(language="sq", product_name="Karrige ngrënieje prej lisi (demo)"),
        ]
        db.add(p)
        created["products"] += 1
    db.commit()
    return created


def main() -> int:
    password = get_settings().seed_demo_password
    if len(password) < 12:
        print("Set SEED_DEMO_PASSWORD (at least 12 characters) in .env or the environment.", file=sys.stderr)
        return 2
    with get_sessionmaker()() as db:
        print("seed:", seed(db, password))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
