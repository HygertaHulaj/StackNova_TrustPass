"""Evidence documents: validation of uploaded files and their projection into the passport payload."""

import base64
import binascii
import hashlib
import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.database.models import EvidenceDocument

from .schemas import MAX_FILE_BYTES

# Magic numbers decide the type; the client's file name or MIME type is never trusted.
_SIGNATURES: tuple[tuple[bytes, str], ...] = (
    (b"%PDF-", "application/pdf"),
    (b"\x89PNG\r\n\x1a\n", "image/png"),
    (b"\xff\xd8\xff", "image/jpeg"),
)
EXTENSIONS = {"application/pdf": "pdf", "image/png": "png", "image/jpeg": "jpg"}


def decode_file(content_base64: str) -> tuple[bytes, str, str]:
    """Returns (bytes, content type, sha256 hex). Raises 413/422 problems for invalid files."""
    try:
        data = base64.b64decode(content_base64, validate=True)
    except (binascii.Error, ValueError):
        raise ApiError(422, "The file is not valid base64", "", "evidence_invalid_file") from None
    if not data:
        raise ApiError(422, "The file is empty", "", "evidence_invalid_file")
    if len(data) > MAX_FILE_BYTES:
        raise ApiError(413, "The file is larger than 4 MiB", "", "evidence_too_large")
    content_type = next((ct for magic, ct in _SIGNATURES if data.startswith(magic)), None)
    if content_type is None:
        raise ApiError(422, "Only PDF, PNG and JPEG files are accepted", "", "evidence_unsupported_type")
    return data, content_type, hashlib.sha256(data).hexdigest()


def list_for_product(db: Session, product_id: uuid.UUID) -> list[EvidenceDocument]:
    return list(
        db.scalars(
            select(EvidenceDocument)
            .where(EvidenceDocument.product_id == product_id)
            .order_by(EvidenceDocument.created_at, EvidenceDocument.id)
        )
    )


def payload_entries(documents: list[EvidenceDocument]) -> list[dict[str, Any]]:
    """`complianceEvidence` items (schema v1): PUBLIC documents only, metadata + SHA-256, never the file."""
    out: list[dict[str, Any]] = []
    for d in documents:
        if d.visibility != "PUBLIC":
            continue
        row: dict[str, Any] = {
            "documentType": d.document_type,
            "title": d.title,
            "issuer": d.issuer,
            "sha256": d.sha256,
            "reviewStatus": "SELF_DECLARED",
        }
        if d.certificate_number:
            row["certificateNumber"] = d.certificate_number
        if d.issue_date:
            row["issueDate"] = d.issue_date.isoformat()
        if d.expiry_date:
            row["expiryDate"] = d.expiry_date.isoformat()
        out.append(row)
    out.sort(key=lambda r: (r["documentType"], r["title"], r["sha256"]))
    return out
