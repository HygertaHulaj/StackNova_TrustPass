"""Organisation workspace views (sidebar pages): passports, evidence, audit log, organisation profile.

Read-only. Every query is scoped by `ctx.organization_id`; nothing from another tenant is ever listed.
"""

from typing import Any, Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.database.models import (
    AuditLog,
    EvidenceDocument,
    Membership,
    Organization,
    Passport,
    PassportVersion,
    Product,
    User,
)
from app.database.session import get_db
from app.modules.organizations.deps import MemberContext, current_member, require_role
from app.modules.passports.router import public_url

from .schemas import AuditEntry, AuditPage, EvidenceOverviewItem, MemberOut, OrganizationOut, PassportListItem

router = APIRouter(tags=["workspace"])
owner_only = require_role("OWNER")
_ERR: dict[int | str, dict[str, Any]] = {401: {}, 403: {}}


def _names(product: Product) -> dict[str, str]:
    return {t.language: t.product_name for t in product.translations if t.product_name}


@router.get("/passports", response_model=list[PassportListItem], responses=_ERR)
def list_passports(
    status: Literal["ACTIVE", "REVOKED"] | None = Query(None),
    ctx: MemberContext = Depends(current_member),
    db: Session = Depends(get_db),
) -> list[PassportListItem]:
    """Published passports only (a passport row without a confirmed version is not a passport yet)."""
    stats = (
        select(
            PassportVersion.passport_id,
            func.min(PassportVersion.published_at).label("first"),
            func.max(PassportVersion.published_at).label("last"),
        )
        .group_by(PassportVersion.passport_id)
        .subquery()
    )
    stmt = (
        select(Passport, stats.c.first, stats.c.last)
        .join(stats, stats.c.passport_id == Passport.id)
        .where(Passport.organization_id == ctx.organization_id, Passport.current_version.is_not(None))
        .options(selectinload(Passport.product).selectinload(Product.translations))
        .order_by(stats.c.last.desc(), Passport.id)
    )
    if status:
        stmt = stmt.where(Passport.status == status)
    rows = db.execute(stmt).all()
    counts = dict(
        db.execute(
            select(EvidenceDocument.product_id, func.count())
            .where(
                EvidenceDocument.organization_id == ctx.organization_id,
                EvidenceDocument.first_published_version.is_not(None),
            )
            .group_by(EvidenceDocument.product_id)
        ).all()
    )
    return [
        PassportListItem(
            public_id=p.public_id,
            status=p.status,
            current_version=p.current_version or 0,
            product_id=p.product_id,
            sku=p.product.sku,
            product_name=_names(p.product),
            first_published_at=first,
            last_published_at=last,
            tar_id=p.tar_id or "",
            public_url=public_url(p.public_id),
            evidence_count=counts.get(p.product_id, 0),
        )
        for p, first, last in rows
    ]


@router.get("/evidence", response_model=list[EvidenceOverviewItem], responses=_ERR)
def evidence_overview(
    ctx: MemberContext = Depends(current_member), db: Session = Depends(get_db)
) -> list[EvidenceOverviewItem]:
    """All documents of the organisation, soonest expiry first (documents without expiry last)."""
    rows = db.execute(
        select(EvidenceDocument, Product)
        .join(Product, Product.id == EvidenceDocument.product_id)
        .where(EvidenceDocument.organization_id == ctx.organization_id)
        .options(selectinload(Product.translations))
        .order_by(EvidenceDocument.expiry_date.asc().nulls_last(), EvidenceDocument.created_at.desc())
    ).all()
    return [
        EvidenceOverviewItem.model_validate(
            {
                **{k: getattr(d, k) for k in EvidenceOverviewItem.model_fields if hasattr(d, k)},
                "product_id": prod.id,
                "sku": prod.sku,
                "product_name": _names(prod),
            }
        )
        for d, prod in rows
    ]


@router.get("/audit-log", response_model=AuditPage, responses=_ERR)
def audit_log(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100, alias="pageSize"),
    ctx: MemberContext = Depends(owner_only),
    db: Session = Depends(get_db),
) -> AuditPage:
    """The organisation's audit trail, newest first. Owners only. Read-only: there is no API to change it."""
    base = select(AuditLog).where(AuditLog.organization_id == ctx.organization_id)
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = db.execute(
        select(AuditLog, User.full_name, User.email)
        .outerjoin(User, User.id == AuditLog.actor_user_id)
        .where(AuditLog.organization_id == ctx.organization_id)
        .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    items = [
        AuditEntry(
            id=a.id,
            created_at=a.created_at,
            action=a.action,
            resource_type=a.resource_type,
            resource_id=a.resource_id,
            actor_name=name,
            actor_email=email,
            details=a.details or {},
        )
        for a, name, email in rows
    ]
    return AuditPage(items=items, total=total, page=page, page_size=page_size)


@router.get("/organization", response_model=OrganizationOut, responses=_ERR)
def organization(ctx: MemberContext = Depends(current_member), db: Session = Depends(get_db)) -> OrganizationOut:
    org = db.get(Organization, ctx.organization_id)
    assert org is not None
    members = db.execute(
        select(Membership, User)
        .join(User, User.id == Membership.user_id)
        .where(Membership.organization_id == org.id)
        .order_by(Membership.created_at, User.email)
    ).all()
    return OrganizationOut(
        id=org.id,
        public_identifier=org.public_identifier,
        name=org.name,
        organization_type=org.organization_type,
        country_code=org.country_code,
        registration_number=org.registration_number,
        website=org.website,
        contact_email=org.contact_email,
        verification_status=org.verification_status,  # type: ignore[arg-type]
        created_at=org.created_at,
        members=[
            MemberOut(full_name=u.full_name, email=u.email, role=m.role, status=m.status, joined_at=m.created_at)
            for m, u in members
        ],
    )
