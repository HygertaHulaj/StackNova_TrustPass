"""Manufacturer-side evidence endpoints (organisation-scoped; another tenant's resource is 404)."""

import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Path, Query, Request, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, undefer

from app.core.errors import ApiError
from app.database.models import EvidenceDocument
from app.database.session import get_db
from app.modules.audit.service import record
from app.modules.organizations.deps import WRITE_ROLES, MemberContext, current_member, require_role
from app.modules.products import service as products

from . import service
from .schemas import EvidenceIn, EvidenceOut

router = APIRouter(tags=["evidence"])
writer = require_role(*WRITE_ROLES)
ProductId = Annotated[uuid.UUID, Path()]
_ERR: dict[int | str, dict[str, Any]] = {401: {}, 403: {}, 404: {}, 409: {}, 413: {}, 422: {}}


def file_response(doc: EvidenceDocument, data: bytes) -> Response:
    name = f"{doc.sha256[:12]}.{service.EXTENSIONS[doc.content_type]}"
    return Response(
        data,
        media_type=doc.content_type,
        headers={
            "Content-Disposition": f'attachment; filename="{name}"',
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'none'; sandbox",
            "Cache-Control": "private, no-store",
        },
    )


def _load(db: Session, product_id: uuid.UUID, evidence_id: uuid.UUID) -> EvidenceDocument:
    doc = db.scalar(
        select(EvidenceDocument).where(EvidenceDocument.id == evidence_id, EvidenceDocument.product_id == product_id)
    )
    if doc is None:
        raise ApiError(404, "Document not found", "", "evidence_not_found")
    return doc


@router.get("/products/{product_id}/evidence", response_model=list[EvidenceOut], responses=_ERR)
def list_evidence(
    product_id: ProductId, ctx: MemberContext = Depends(current_member), db: Session = Depends(get_db)
) -> list[EvidenceOut]:
    product = products.load(db, ctx.organization_id, product_id)
    return [EvidenceOut.model_validate(d) for d in service.list_for_product(db, product.id)]


@router.post(
    "/products/{product_id}/evidence", response_model=EvidenceOut, status_code=status.HTTP_201_CREATED, responses=_ERR
)
def add_evidence(
    product_id: ProductId,
    body: EvidenceIn,
    request: Request,
    ctx: MemberContext = Depends(writer),
    db: Session = Depends(get_db),
) -> EvidenceOut:
    """Attaches a document to the draft (bumps draftRevision). PUBLIC documents enter the next published version
    as metadata + SHA-256; the file is served publicly only once a published version references that hash."""
    product = products.load(db, ctx.organization_id, product_id, for_update=True)
    products.check_editable(product, body.expected_revision)
    data, content_type, digest = service.decode_file(body.content_base64)
    doc = EvidenceDocument(
        product_id=product.id,
        organization_id=ctx.organization_id,
        document_type=body.document_type,
        title=body.title,
        issuer=body.issuer,
        certificate_number=body.certificate_number,
        issue_date=body.issue_date,
        expiry_date=body.expiry_date,
        visibility=body.visibility,
        file_name=body.file_name,
        content_type=content_type,
        size_bytes=len(data),
        sha256=digest,
        content=data,
        created_by=ctx.user.id,
    )
    db.add(doc)
    products.bump(product)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise ApiError(409, "This file is already attached to the product", "", "evidence_duplicate") from None
    record(
        db,
        request,
        "evidence.create",
        "evidence_document",
        str(doc.id),
        ctx.user.id,
        ctx.organization_id,
        {"sha256": digest, "visibility": body.visibility, "revision": product.draft_revision},
    )
    db.commit()
    return EvidenceOut.model_validate(doc)


@router.get("/products/{product_id}/evidence/{evidence_id}/file", response_class=Response, responses=_ERR)
def download_evidence(
    product_id: ProductId,
    evidence_id: uuid.UUID,
    ctx: MemberContext = Depends(current_member),
    db: Session = Depends(get_db),
) -> Response:
    product = products.load(db, ctx.organization_id, product_id)
    doc = db.scalar(
        select(EvidenceDocument)
        .options(undefer(EvidenceDocument.content))
        .where(EvidenceDocument.id == evidence_id, EvidenceDocument.product_id == product.id)
    )
    if doc is None:
        raise ApiError(404, "Document not found", "", "evidence_not_found")
    return file_response(doc, doc.content)


@router.delete("/products/{product_id}/evidence/{evidence_id}", status_code=status.HTTP_204_NO_CONTENT, responses=_ERR)
def delete_evidence(
    product_id: ProductId,
    evidence_id: uuid.UUID,
    request: Request,
    expected_revision: int = Query(ge=1, alias="expectedRevision"),
    ctx: MemberContext = Depends(writer),
    db: Session = Depends(get_db),
) -> Response:
    """Only documents that were never published can be removed: an anchored hash must stay downloadable."""
    product = products.load(db, ctx.organization_id, product_id, for_update=True)
    products.check_editable(product, expected_revision)
    doc = _load(db, product.id, evidence_id)
    if doc.first_published_version is not None:
        raise ApiError(409, "Published documents cannot be removed", "", "evidence_published")
    db.delete(doc)
    products.bump(product)
    record(db, request, "evidence.delete", "evidence_document", str(evidence_id), ctx.user.id, ctx.organization_id)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
