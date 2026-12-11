"""Public, unauthenticated endpoints. They expose ONLY published, anchored versions, never drafts."""

import io
from typing import Any

import segno
from fastapi import APIRouter, Depends, Path, Query, Response
from sqlalchemy import select
from sqlalchemy.orm import Session, undefer

from app.core.config import get_settings
from app.core.errors import ApiError
from app.database.models import EvidenceDocument, Passport, PassportVersion
from app.database.session import get_db
from app.integrations.compellio.blockchain import ChainReader
from app.integrations.compellio.canonicalize import canonical_bytes, sha256_hex
from app.integrations.compellio.exceptions import CompellioError
from app.integrations.compellio.registry import RegistryClient
from app.integrations.compellio.verification import verify
from app.modules.evidence.router import file_response

from .clients import get_chain, get_registry
from .publication import payload_from
from .router import public_url
from .schemas import AnchorInfo, PublicPassport, PublicVersionSummary, VerificationOut, VerifyPayloadIn

router = APIRouter(prefix="/public", tags=["public"])
_404: dict[int | str, dict[str, Any]] = {404: {}}
MAX_TAMPER_BYTES = 64_000


def _passport(db: Session, public_id: str) -> tuple[Passport, list[PassportVersion]]:
    passport = db.scalar(select(Passport).where(Passport.public_id == public_id.upper()))
    versions = (
        list(
            db.scalars(
                select(PassportVersion)
                .where(PassportVersion.passport_id == passport.id)
                .order_by(PassportVersion.passport_version)
            )
        )
        if passport
        else []
    )
    if passport is None or not versions:  # never-published passports do not exist publicly
        raise ApiError(404, "Passport not found", "", "passport_not_found")
    return passport, versions


def _pick(versions: list[PassportVersion], number: int | None) -> PassportVersion:
    if number is None:
        return versions[-1]
    for v in versions:
        if v.passport_version == number:
            return v
    raise ApiError(404, "Passport version not found", "", "version_not_found")


@router.get("/passports/{public_id}", response_model=PublicPassport, responses=_404)
def get_passport(
    public_id: str, version: int | None = Query(None, ge=1), db: Session = Depends(get_db)
) -> PublicPassport:
    passport, versions = _passport(db, public_id)
    v = _pick(versions, version)
    return PublicPassport(
        public_id=passport.public_id,
        status=passport.status,  # type: ignore[arg-type]
        current_version=versions[-1].passport_version,
        passport_version=v.passport_version,
        is_current=v is versions[-1],
        published_at=v.published_at,
        anchor=AnchorInfo(
            tar_id=v.tar_id,
            chain_id=v.chain_id,
            contract_address=v.contract_address,
            registry_version=v.registry_version,
            onchain_index=v.onchain_index,
            checksum=v.checksum,
        ),
        payload=payload_from(v),
        versions=[PublicVersionSummary.model_validate(x) for x in reversed(versions)],
    )


def _changed(a: Any, b: Any, path: str = "", out: list[str] | None = None) -> list[str]:
    out = [] if out is None else out
    if len(out) >= 20:
        return out
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            _changed(a.get(k), b.get(k), f"{path}.{k}" if path else k, out)
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b, strict=True)):
            _changed(x, y, f"{path}[{i}]", out)
    elif a != b:
        out.append(path or "(root)")
    return out


def _verify(
    chain: ChainReader, v: PassportVersion, public_id: str, payload: Any, registry: RegistryClient | None
) -> VerificationOut:
    s = get_settings()
    r = verify(chain, payload, v.tar_id, v.onchain_index, s.blockchain_chain_id)
    copy = "NOT_CHECKED"
    if registry is not None:  # also show that the Registry's off-chain copy is the same document
        try:
            import json

            raw = registry.get_raw_version(v.tar_id, v.registry_version)
            copy = "MATCH" if sha256_hex(canonical_bytes(json.loads(raw))) == v.checksum else "MISMATCH"
        except (CompellioError, ValueError):
            copy = "UNAVAILABLE"
    return VerificationOut.model_validate(
        {
            "status": r.status.value,
            "public_id": public_id,
            "passport_version": v.passport_version,
            "tar_id": r.tar_id,
            "chain_id": r.chain_id,
            "contract_address": r.contract_address,
            "onchain_index": r.onchain_index,
            "registry_version": v.registry_version,
            "calculated_checksum": r.calculated_checksum,
            "blockchain_checksum": r.blockchain_checksum,
            "registry_copy": copy,
            "hash_algorithm": r.hash_algorithm,
            "canonicalization": r.canonicalization,
            "checked_at": r.checked_at,
            "error_code": r.error_code,
        }
    )


@router.get("/passports/{public_id}/verify", response_model=VerificationOut, responses=_404)
def verify_version(
    public_id: str,
    version: int | None = Query(None, ge=1),
    db: Session = Depends(get_db),
    chain: ChainReader = Depends(get_chain),
    registry: RegistryClient = Depends(get_registry),
) -> VerificationOut:
    """Recomputes SHA-256(JCS(stored document)) and compares it with getChecksum(onchainIndex) read over RPC."""
    passport, versions = _passport(db, public_id)
    v = _pick(versions, version)
    db.close()  # no DB transaction held during RPC/HTTP calls
    return _verify(chain, v, passport.public_id, payload_from(v), registry)


@router.post("/passports/{public_id}/verify-payload", response_model=VerificationOut, responses={404: {}, 413: {}})
def verify_payload(
    public_id: str, body: VerifyPayloadIn, db: Session = Depends(get_db), chain: ChainReader = Depends(get_chain)
) -> VerificationOut:
    """Tamper demonstration: verify a document YOU supply against the anchored version. Stateless; stores nothing."""
    if len(canonical_bytes(body.payload)) > MAX_TAMPER_BYTES:
        raise ApiError(413, "Payload too large", "", "payload_too_large")
    passport, versions = _passport(db, public_id)
    v = _pick(versions, body.version)
    db.close()
    out = _verify(chain, v, passport.public_id, body.payload, None)
    out.changed_fields = _changed(payload_from(v), body.payload)
    return out


def _qr(public_id: str, db: Session) -> segno.QRCode:
    passport, _ = _passport(db, public_id)
    return segno.make(public_url(passport.public_id), error="m")


@router.get("/passports/{public_id}/qr.svg", response_class=Response, responses=_404)
def qr_svg(public_id: str, db: Session = Depends(get_db)) -> Response:
    buf = io.BytesIO()
    _qr(public_id, db).save(buf, kind="svg", scale=8, border=4, xmldecl=False)
    return Response(buf.getvalue(), media_type="image/svg+xml", headers={"Cache-Control": "public, max-age=3600"})


@router.get("/passports/{public_id}/qr.png", response_class=Response, responses=_404)
def qr_png(public_id: str, db: Session = Depends(get_db)) -> Response:
    buf = io.BytesIO()
    _qr(public_id, db).save(buf, kind="png", scale=10, border=4)
    return Response(
        buf.getvalue(),
        media_type="image/png",
        headers={
            "Cache-Control": "public, max-age=3600",
            "Content-Disposition": f'inline; filename="{public_id.upper()}.png"',
        },
    )


@router.get("/passports/{public_id}/evidence/{sha256}", response_class=Response, responses=_404)
def evidence_file(
    public_id: str,
    sha256: str = Path(pattern="^[0-9a-f]{64}$"),
    db: Session = Depends(get_db),
) -> Response:
    """A supporting document, served only if a published version of this passport lists its SHA-256.
    Anyone can hash the download and compare it with the anchored `complianceEvidence[].sha256`."""
    passport, versions = _passport(db, public_id)
    listed = any(d.get("sha256") == sha256 for v in versions for d in payload_from(v).get("complianceEvidence", []))
    doc = (
        db.scalar(
            select(EvidenceDocument)
            .options(undefer(EvidenceDocument.content))
            .where(
                EvidenceDocument.product_id == passport.product_id,
                EvidenceDocument.sha256 == sha256,
                EvidenceDocument.visibility == "PUBLIC",
            )
        )
        if listed
        else None
    )
    if doc is None:
        raise ApiError(404, "Document not found", "", "evidence_not_found")
    response = file_response(doc, doc.content)
    response.headers["Cache-Control"] = "public, max-age=3600"
    return response
