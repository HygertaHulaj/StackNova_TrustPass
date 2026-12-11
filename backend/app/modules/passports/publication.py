"""Publication (ADR-003, ADR-006): freeze the payload in the API, anchor it in the single worker.

Failure policy: anything that fails BEFORE a request reached the Registry is FAILED (safe to retry).
After the Registry may have acted, only a clear rejection or a proven divergence is FAILED; every other
outcome is UNKNOWN and is never retried automatically. Reconcile UNKNOWN jobs with `reconcile()`.
"""

import logging
import uuid
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any, Protocol

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.database.models import (
    ACTIVE_JOB_STATUSES,
    EvidenceDocument,
    LifecycleEvent,
    Organization,
    Passport,
    PassportVersion,
    PublicationJob,
)
from app.integrations.compellio.anchoring import AnchorResult, Chain, anchor
from app.integrations.compellio.canonicalize import canonical_bytes, normalize_checksum, sha256_hex
from app.integrations.compellio.exceptions import (
    AnchoringDivergence,
    CompellioError,
    RegistryNotFound,
    RegistryRejected,
    RegistryUnavailable,
)
from app.integrations.compellio.schemas import TarRecord
from app.integrations.compellio.tar_id import TarId
from app.modules.audit.service import record
from app.modules.evidence import service as evidence
from app.modules.products import service as products

from .builder import build_payload, new_public_id, schema_errors, utc_stamp

log = logging.getLogger("trustpass.publication")


class Registry(Protocol):
    def create(self, canonical: bytes) -> TarRecord: ...
    def update(self, tar_id: str, canonical: bytes) -> TarRecord: ...
    def find(self, needle: str) -> list[TarRecord]: ...


def _now() -> datetime:
    return datetime.now(UTC)


def active_job(db: Session, passport_id: uuid.UUID) -> PublicationJob | None:
    return db.scalar(
        select(PublicationJob).where(
            PublicationJob.passport_id == passport_id, PublicationJob.status.in_(ACTIVE_JOB_STATUSES)
        )
    )


def latest_version(db: Session, passport_id: uuid.UUID) -> PassportVersion | None:
    return db.scalar(
        select(PassportVersion)
        .where(PassportVersion.passport_id == passport_id)
        .order_by(PassportVersion.passport_version.desc())
        .limit(1)
    )


def events_of(db: Session, product_id: uuid.UUID) -> list[LifecycleEvent]:
    return list(db.scalars(select(LifecycleEvent).where(LifecycleEvent.product_id == product_id)))


# ---------------------------------------------------------------- API side: freeze payload + queue job
def request_publish(
    db: Session, org_id: uuid.UUID, product_id: uuid.UUID, expected_revision: int, user_id: uuid.UUID
) -> PublicationJob:
    product = products.load(db, org_id, product_id, for_update=True)
    products.check_editable(product, expected_revision)
    ready = products.readiness(product)
    if not ready.ready:
        raise ApiError(
            422,
            "The product is not ready to publish",
            "",
            "not_ready",
            issues=[i.model_dump(by_alias=True) for i in ready.issues],
        )
    org = db.get(Organization, org_id)
    assert org is not None
    passport = db.scalar(select(Passport).where(Passport.product_id == product.id).with_for_update())
    if passport is None:
        passport = Passport(organization_id=org_id, product_id=product.id, public_id=new_public_id(), status="ACTIVE")
        db.add(passport)
        db.flush()
    if passport.status == "REVOKED":
        raise ApiError(409, "This passport was revoked; it cannot be published again", "", "passport_revoked")
    _ensure_idle(db, passport)
    previous = latest_version(db, passport.id)
    if previous is not None and previous.draft_revision == product.draft_revision:
        raise ApiError(409, "Nothing changed since the last published version", "", "no_changes")

    job_id = uuid.uuid4()
    version = (passport.current_version or 0) + 1
    payload = build_payload(
        product=product,
        organization=org,
        events=events_of(db, product.id),
        public_id=passport.public_id,
        passport_version=version,
        publication_id=job_id,
        published_at=_now(),
        previous_checksum=previous.checksum if previous else None,
        evidence=evidence.payload_entries(evidence.list_for_product(db, product.id)),
    )
    return _queue(
        db, passport, job_id, user_id, "UPDATE" if passport.tar_id else "CREATE", payload, product.draft_revision
    )


def _ensure_idle(db: Session, passport: Passport) -> None:
    running = active_job(db, passport.id)
    if running is not None:
        raise ApiError(
            409,
            "A publication is already in progress",
            "",
            "publication_in_progress",
            jobId=str(running.id),
            jobStatus=running.status,
        )


def _queue(
    db: Session,
    passport: Passport,
    job_id: uuid.UUID,
    user_id: uuid.UUID,
    kind: str,
    payload: dict[str, Any],
    draft_revision: int,
) -> PublicationJob:
    problems = schema_errors(payload)
    if problems:  # readiness should prevent this; never anchor a payload that breaks our own schema
        raise ApiError(422, "The passport does not match schema v1", "", "schema_invalid", errors=problems)
    canonical = canonical_bytes(payload)
    job = PublicationJob(
        id=job_id,
        passport_id=passport.id,
        organization_id=passport.organization_id,
        requested_by=user_id,
        kind=kind,
        status="QUEUED",
        passport_version=payload["passportVersion"],
        draft_revision=draft_revision,
        payload=payload,
        canonical_payload=canonical,
        checksum=sha256_hex(canonical),
    )
    db.add(job)
    try:
        db.flush()
    except IntegrityError:  # partial unique index: one active job per passport
        db.rollback()
        raise ApiError(409, "A publication is already in progress", "", "publication_in_progress") from None
    return job


def request_revoke(db: Session, org_id: uuid.UUID, product_id: uuid.UUID, user_id: uuid.UUID) -> PublicationJob:
    """Revocation is a new anchored version: the last published document with `status: REVOKED`.

    Unpublished draft changes are NOT included (revoking must not publish new claims). Earlier versions stay
    readable and keep verifying: revocation changes the passport's business status, not past integrity.
    """
    product = products.load(db, org_id, product_id, for_update=True)
    passport = db.scalar(select(Passport).where(Passport.product_id == product.id).with_for_update())
    previous = latest_version(db, passport.id) if passport else None
    if passport is None or previous is None:
        raise ApiError(409, "Only a published passport can be revoked", "", "not_published")
    if passport.status == "REVOKED":
        raise ApiError(409, "This passport is already revoked", "", "passport_revoked")
    _ensure_idle(db, passport)
    job_id = uuid.uuid4()
    payload = dict(payload_from(previous))
    payload.update(
        status="REVOKED",
        passportVersion=previous.passport_version + 1,
        publicationId=str(job_id),
        publishedAt=utc_stamp(_now()),
        previousChecksum=previous.checksum,
    )
    return _queue(db, passport, job_id, user_id, "UPDATE", payload, previous.draft_revision)


# ---------------------------------------------------------------- worker side
class _SendTracker:
    """Records whether a write request was handed to the Registry client (decides FAILED vs UNKNOWN)."""

    def __init__(self, inner: Registry) -> None:
        self.inner, self.sent = inner, False

    def create(self, canonical: bytes) -> TarRecord:
        self.sent = True
        return self.inner.create(canonical)

    def update(self, tar_id: str, canonical: bytes) -> TarRecord:
        self.sent = True
        return self.inner.update(tar_id, canonical)


def classify(exc: Exception, sent: bool) -> tuple[str, str]:
    """Returns (job status, error code)."""
    code = type(exc).__name__
    if not sent:
        return "FAILED", {"ChainUnavailable": "CHAIN_UNAVAILABLE", "InvalidTarId": "WRONG_NETWORK"}.get(code, code)
    if isinstance(exc, RegistryUnavailable):  # connection refused: the request never arrived
        return "FAILED", "REGISTRY_UNAVAILABLE"
    if isinstance(exc, RegistryRejected):
        return "FAILED", "REGISTRY_REJECTED"
    if isinstance(exc, RegistryNotFound):
        return "FAILED", "TAR_NOT_FOUND"
    if isinstance(exc, AnchoringDivergence):
        return "FAILED", "REGISTRY_ONCHAIN_DIVERGENCE"
    return "UNKNOWN", "AMBIGUOUS_WRITE" if isinstance(exc, CompellioError) else "UNEXPECTED_ERROR"


def _detail(exc: Exception) -> str:
    ctx = getattr(exc, "context", None)
    return f"{exc}"[:400] + (f" {ctx}"[:600] if ctx else "")


def complete(db: Session, job: PublicationJob, result: AnchorResult) -> PassportVersion:
    """Persist a verified anchoring result. Caller commits."""
    passport = db.get(Passport, job.passport_id, with_for_update=True)
    assert passport is not None
    if passport.tar_id is None:
        passport.tar_id = result.tar_id
    version = PassportVersion(
        passport_id=passport.id,
        passport_version=job.passport_version,
        payload=job.payload,
        canonical_payload=job.canonical_payload,
        checksum=result.checksum,
        tar_id=result.tar_id,
        chain_id=result.chain_id,
        contract_address=result.contract_address,
        registry_version=result.registry_version,
        onchain_index=result.onchain_index,
        registry_receipt=result.receipt,
        publication_job_id=job.id,
        draft_revision=job.draft_revision,
        published_at=datetime.fromisoformat(job.payload["publishedAt"].replace("Z", "+00:00")),
    )
    db.add(version)
    passport.current_version = job.passport_version
    published_ids = {e["eventId"] for e in job.payload.get("lifecycleEvents", [])}
    for ev in db.scalars(
        select(LifecycleEvent).where(
            LifecycleEvent.product_id == passport.product_id, LifecycleEvent.first_published_version.is_(None)
        )
    ):
        if str(ev.id) in published_ids:
            ev.first_published_version = job.passport_version
    published_hashes = {d["sha256"] for d in job.payload.get("complianceEvidence", [])}
    for doc in db.scalars(
        select(EvidenceDocument).where(
            EvidenceDocument.product_id == passport.product_id, EvidenceDocument.first_published_version.is_(None)
        )
    ):
        if doc.sha256 in published_hashes:
            doc.first_published_version = job.passport_version
    if job.payload.get("status") == "REVOKED":
        passport.status = "REVOKED"
    job.status, job.finished_at, job.error_code, job.error_detail = "SUCCEEDED", _now(), None, None
    record(
        db,
        None,
        "passport.published",
        "passport",
        str(passport.id),
        job.requested_by,
        job.organization_id,
        {
            "passportVersion": job.passport_version,
            "tarId": result.tar_id,
            "registryVersion": result.registry_version,
            "onchainIndex": result.onchain_index,
            "checksum": result.checksum,
        },
    )
    return version


def _finish(db: Session, job: PublicationJob, status: str, code: str, detail: str) -> None:
    job.status, job.error_code, job.error_detail, job.finished_at = status, code, detail, _now()
    record(
        db,
        None,
        f"passport.publish_{status.lower()}",
        "publication_job",
        str(job.id),
        job.requested_by,
        job.organization_id,
        {"errorCode": code},
    )


def process_next(
    session_factory: Callable[[], Session], registry: Registry, chain: Chain, chain_id: int
) -> PublicationJob | None:
    """Claim the oldest QUEUED job and anchor it. External calls run outside any DB transaction."""
    with session_factory() as db:
        job = db.scalar(
            select(PublicationJob)
            .where(PublicationJob.status == "QUEUED")
            .order_by(PublicationJob.created_at)
            .with_for_update(skip_locked=True)
            .limit(1)
        )
        if job is None:
            return None
        passport = db.get(Passport, job.passport_id)
        assert passport is not None
        job.status, job.started_at = "PROCESSING", _now()
        job_id, canonical = job.id, job.canonical_payload
        tar_id = passport.tar_id if job.kind == "UPDATE" else None
        db.commit()

    tracker = _SendTracker(registry)
    log.info("publishing job=%s kind=%s", job_id, "UPDATE" if tar_id else "CREATE")
    try:
        result = anchor(tracker, chain, canonical, chain_id, tar_id=tar_id)
        error: tuple[str, str, str] | None = None
    except Exception as exc:  # noqa: BLE001 - every outcome must be recorded, never lost
        status, code = classify(exc, tracker.sent)
        error = (status, code, _detail(exc))
        log.warning("publication job=%s -> %s %s", job_id, status, code)

    with session_factory() as db:
        job = db.get(PublicationJob, job_id, with_for_update=True)
        assert job is not None
        if error is None:
            complete(db, job, result)
        else:
            _finish(db, job, *error)
        db.commit()
        db.refresh(job)
        return job


def mark_interrupted(db: Session) -> int:
    """At worker start: a PROCESSING job means the previous worker died mid-write -> UNKNOWN (no auto-retry)."""
    jobs = list(db.scalars(select(PublicationJob).where(PublicationJob.status == "PROCESSING").with_for_update()))
    for job in jobs:
        _finish(db, job, "UNKNOWN", "WORKER_INTERRUPTED", "Worker stopped while the job was processing")
    db.commit()
    return len(jobs)


# ---------------------------------------------------------------- reconciliation of UNKNOWN jobs
def reconcile(db: Session, job: PublicationJob, registry: Registry, chain: Chain, chain_id: int) -> PublicationJob:
    """Search the Registry for this job's publicationId nonce and decide from independent chain evidence.

    Registry and chain reads happen before the short write transaction. Raises CompellioError if either is
    unreachable (the job then stays UNKNOWN).
    """
    if job.status != "UNKNOWN":
        raise ApiError(409, "Only jobs with status UNKNOWN can be reconciled", "", "not_unknown")
    passport = db.get(Passport, job.passport_id)
    assert passport is not None
    db.commit()  # release locks before external calls

    matches = {r.id: r for r in registry.find(str(job.id)) if normalize_checksum(r.checksum) == job.checksum}
    found: AnchorResult | None = None
    for match in matches.values():
        tid = TarId.parse(match.id)
        if tid.chain_id != chain_id or (passport.tar_id and str(tid) != passport.tar_id):
            continue
        total = chain.total_versions(tid.contract_address)
        for index in range(total - 1, -1, -1):
            if chain.checksum_at(tid.contract_address, index) == job.checksum:
                found = AnchorResult(
                    str(tid), tid.chain_id, tid.contract_address, match.version, index, job.checksum, match.receipt
                )
                break
        if found:
            break

    job = db.get(PublicationJob, job.id, with_for_update=True)  # type: ignore[assignment]
    assert job is not None
    if job.status != "UNKNOWN":
        return job
    if found is not None:
        complete(db, job, found)
    elif matches:
        _finish(
            db,
            job,
            "FAILED",
            "REGISTRY_ONCHAIN_DIVERGENCE",
            "Registry holds this payload but no matching checksum is on chain (reconciled)",
        )
    else:
        _finish(db, job, "FAILED", "NOT_IN_REGISTRY", "The Registry has no record of this publication (reconciled)")
    db.commit()
    db.refresh(job)
    return job


def payload_from(version: PassportVersion) -> Any:
    """The exact anchored document (parsed from the stored canonical bytes, not the JSONB copy)."""
    import json

    return json.loads(version.canonical_payload)
