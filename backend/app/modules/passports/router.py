"""Manufacturer-side publication endpoints (organisation-scoped; another tenant's resource is 404)."""

import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Path, Query, Request, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import ApiError
from app.database.models import LifecycleEvent, Organization, Passport, PassportVersion, PublicationJob
from app.database.session import get_db
from app.integrations.compellio.blockchain import ChainReader
from app.integrations.compellio.exceptions import CompellioError
from app.integrations.compellio.registry import RegistryClient
from app.modules.audit.service import record
from app.modules.organizations.deps import PUBLISH_ROLES, WRITE_ROLES, MemberContext, current_member, require_role
from app.modules.products import service as products

from . import publication
from .clients import get_chain, get_registry
from .schemas import (
    LifecycleEventIn,
    LifecycleEventOut,
    PassportInfo,
    PublicationJobOut,
    PublicationState,
    PublishRequest,
    RevokeRequest,
    VersionSummary,
)

router = APIRouter(tags=["publication"])
publisher = require_role(*PUBLISH_ROLES)
writer = require_role(*WRITE_ROLES)
ProductId = Annotated[uuid.UUID, Path()]
_ERR: dict[int | str, dict[str, Any]] = {401: {}, 403: {}, 404: {}, 409: {}, 422: {}}


def _job_out(job: PublicationJob | None) -> PublicationJobOut | None:
    return PublicationJobOut.model_validate(job) if job else None


def public_url(public_id: str) -> str:
    return f"{get_settings().public_app_url.rstrip('/')}/p/{public_id}"


@router.post(
    "/products/{product_id}/publish",
    response_model=PublicationJobOut,
    status_code=status.HTTP_202_ACCEPTED,
    responses=_ERR,
)
def publish(
    product_id: ProductId,
    body: PublishRequest,
    request: Request,
    ctx: MemberContext = Depends(publisher),
    db: Session = Depends(get_db),
) -> PublicationJobOut:
    """Validates, freezes the payload and queues it. The worker anchors it; poll the job for the outcome."""
    job = publication.request_publish(db, ctx.organization_id, product_id, body.expected_revision, ctx.user.id)
    record(
        db,
        request,
        "passport.publish_requested",
        "publication_job",
        str(job.id),
        ctx.user.id,
        ctx.organization_id,
        {"passportVersion": job.passport_version, "checksum": job.checksum},
    )
    db.commit()
    out = _job_out(job)
    assert out is not None
    return out


@router.post(
    "/products/{product_id}/revoke",
    response_model=PublicationJobOut,
    status_code=status.HTTP_202_ACCEPTED,
    responses=_ERR,
)
def revoke(
    product_id: ProductId,
    body: RevokeRequest,
    request: Request,
    ctx: MemberContext = Depends(publisher),
    db: Session = Depends(get_db),
) -> PublicationJobOut:
    """Queues a new version of the last published document with `status: REVOKED` (anchored like any update).
    Earlier versions stay readable and verifiable. A revoked passport cannot be published again."""
    job = publication.request_revoke(db, ctx.organization_id, product_id, ctx.user.id)
    record(
        db,
        request,
        "passport.revoke_requested",
        "publication_job",
        str(job.id),
        ctx.user.id,
        ctx.organization_id,
        {"passportVersion": job.passport_version, "checksum": job.checksum, "reason": body.reason},
    )
    db.commit()
    out = _job_out(job)
    assert out is not None
    return out


@router.get("/products/{product_id}/publication", response_model=PublicationState, responses=_ERR)
def publication_state(
    product_id: ProductId, ctx: MemberContext = Depends(current_member), db: Session = Depends(get_db)
) -> PublicationState:
    product = products.load(db, ctx.organization_id, product_id)
    passport = db.scalar(select(Passport).where(Passport.product_id == product.id))
    if passport is None:
        return PublicationState(
            draft_revision=product.draft_revision,
            has_unpublished_changes=True,
            passport=None,
            active_job=None,
            last_job=None,
            versions=[],
        )
    versions = list(
        db.scalars(
            select(PassportVersion)
            .where(PassportVersion.passport_id == passport.id)
            .order_by(PassportVersion.passport_version.desc())
        )
    )
    last = db.scalar(
        select(PublicationJob)
        .where(PublicationJob.passport_id == passport.id)
        .order_by(PublicationJob.created_at.desc())
        .limit(1)
    )
    return PublicationState(
        draft_revision=product.draft_revision,
        has_unpublished_changes=not versions or versions[0].draft_revision != product.draft_revision,
        passport=PassportInfo(
            public_id=passport.public_id,
            status=passport.status,  # type: ignore[arg-type]
            current_version=passport.current_version,
            tar_id=passport.tar_id,
            public_url=public_url(passport.public_id),
        ),
        active_job=_job_out(publication.active_job(db, passport.id)),
        last_job=_job_out(last),
        versions=[VersionSummary.model_validate(v) for v in versions],
    )


def _load_job(db: Session, org_id: uuid.UUID, job_id: uuid.UUID) -> PublicationJob:
    job = db.scalar(select(PublicationJob).where(PublicationJob.id == job_id, PublicationJob.organization_id == org_id))
    if job is None:
        raise ApiError(404, "Publication job not found", "", "job_not_found")
    return job


@router.get("/publication-jobs/{job_id}", response_model=PublicationJobOut, responses=_ERR)
def get_job(
    job_id: uuid.UUID, ctx: MemberContext = Depends(current_member), db: Session = Depends(get_db)
) -> PublicationJobOut:
    out = _job_out(_load_job(db, ctx.organization_id, job_id))
    assert out is not None
    return out


@router.post("/publication-jobs/{job_id}/reconcile", response_model=PublicationJobOut, responses={**_ERR, 503: {}})
def reconcile_job(
    job_id: uuid.UUID,
    request: Request,
    ctx: MemberContext = Depends(publisher),
    db: Session = Depends(get_db),
    registry: RegistryClient = Depends(get_registry),
    chain: ChainReader = Depends(get_chain),
) -> PublicationJobOut:
    """Resolve an UNKNOWN job from Registry (/TAR/find by publicationId) and on-chain evidence. Never re-sends."""
    job = _load_job(db, ctx.organization_id, job_id)
    try:
        job = publication.reconcile(db, job, registry, chain, get_settings().blockchain_chain_id)
    except CompellioError:
        db.rollback()
        raise ApiError(
            503, "Registry or chain unavailable; the job stays UNKNOWN", "", "reconcile_unavailable"
        ) from None
    record(
        db,
        request,
        "passport.reconciled",
        "publication_job",
        str(job.id),
        ctx.user.id,
        ctx.organization_id,
        {"status": job.status, "errorCode": job.error_code},
    )
    db.commit()
    out = _job_out(job)
    assert out is not None
    return out


# ---------------------------------------------------------------- lifecycle events
@router.get("/products/{product_id}/lifecycle-events", response_model=list[LifecycleEventOut], responses=_ERR)
def list_events(
    product_id: ProductId, ctx: MemberContext = Depends(current_member), db: Session = Depends(get_db)
) -> list[LifecycleEventOut]:
    product = products.load(db, ctx.organization_id, product_id)
    rows = db.scalars(
        select(LifecycleEvent)
        .where(LifecycleEvent.product_id == product.id)
        .order_by(LifecycleEvent.occurred_at, LifecycleEvent.id)
    )
    return [_event_out(e) for e in rows]


def _event_out(e: LifecycleEvent) -> LifecycleEventOut:
    return LifecycleEventOut.model_validate(
        {
            "id": e.id,
            "type": e.event_type,
            "occurred_at": e.occurred_at,
            "actor": e.actor,
            "description_en": e.description_en,
            "description_sq": e.description_sq,
            "first_published_version": e.first_published_version,
        }
    )


@router.post(
    "/products/{product_id}/lifecycle-events",
    response_model=LifecycleEventOut,
    status_code=status.HTTP_201_CREATED,
    responses=_ERR,
)
def add_event(
    product_id: ProductId,
    body: LifecycleEventIn,
    request: Request,
    ctx: MemberContext = Depends(writer),
    db: Session = Depends(get_db),
) -> LifecycleEventOut:
    """Adds an event to the draft (bumps draftRevision). It appears publicly once the next version is published."""
    product = products.load(db, ctx.organization_id, product_id, for_update=True)
    products.check_editable(product, body.expected_revision)
    org = db.get(Organization, ctx.organization_id)
    assert org is not None
    event = LifecycleEvent(
        product_id=product.id,
        organization_id=ctx.organization_id,
        event_type=body.type,
        occurred_at=body.occurred_at.replace(microsecond=0),
        actor=org.name,
        description_en=body.description_en,
        description_sq=body.description_sq,
        created_by=ctx.user.id,
    )
    db.add(event)
    products.bump(product)
    db.flush()
    record(
        db,
        request,
        "lifecycle.create",
        "lifecycle_event",
        str(event.id),
        ctx.user.id,
        ctx.organization_id,
        {"type": body.type, "revision": product.draft_revision},
    )
    db.commit()
    return _event_out(event)


@router.delete(
    "/products/{product_id}/lifecycle-events/{event_id}", status_code=status.HTTP_204_NO_CONTENT, responses=_ERR
)
def delete_event(
    product_id: ProductId,
    event_id: uuid.UUID,
    request: Request,
    expected_revision: int = Query(ge=1, alias="expectedRevision"),
    ctx: MemberContext = Depends(writer),
    db: Session = Depends(get_db),
) -> Response:
    """Only events that were never published can be removed: published history is never rewritten."""
    product = products.load(db, ctx.organization_id, product_id, for_update=True)
    products.check_editable(product, expected_revision)
    event = db.scalar(
        select(LifecycleEvent).where(LifecycleEvent.id == event_id, LifecycleEvent.product_id == product.id)
    )
    if event is None:
        raise ApiError(404, "Event not found", "", "event_not_found")
    if event.first_published_version is not None:
        raise ApiError(409, "Published events cannot be removed", "", "event_published")
    db.delete(event)
    products.bump(product)
    record(db, request, "lifecycle.delete", "lifecycle_event", str(event_id), ctx.user.id, ctx.organization_id)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
