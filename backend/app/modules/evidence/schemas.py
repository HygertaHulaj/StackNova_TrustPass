import uuid
from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, Field, model_validator

from app.core.schema import CamelModel
from app.modules.products.schemas import _clean

DocumentType = Literal["CERTIFICATE", "TEST_REPORT", "DECLARATION", "MANUAL", "OTHER"]
Visibility = Literal["PUBLIC", "PRIVATE"]
MAX_FILE_BYTES = 4 * 1024 * 1024  # 4 MiB: certificates and test reports, not media libraries


def _required(v: str | None) -> str:
    if v is None:
        raise ValueError("This field is required")
    return v


Required200 = Annotated[str, Field(max_length=200), AfterValidator(_clean), AfterValidator(_required)]
Optional100 = Annotated[str | None, Field(default=None, max_length=100), AfterValidator(_clean)]


class EvidenceIn(CamelModel):
    expected_revision: int = Field(ge=1)
    document_type: DocumentType
    title: Required200
    issuer: Required200
    certificate_number: Optional100 = None
    issue_date: date | None = None
    expiry_date: date | None = None
    visibility: Visibility = "PUBLIC"
    file_name: Required200
    content_base64: str = Field(
        max_length=(MAX_FILE_BYTES * 4) // 3 + 8,
        description="The file, base64-encoded. PDF, PNG or JPEG; at most 4 MiB. The type is read from the content.",
    )

    @model_validator(mode="after")
    def _dates(self) -> "EvidenceIn":
        if self.issue_date and self.expiry_date and self.expiry_date < self.issue_date:
            raise ValueError("The expiry date cannot be before the issue date")
        return self


class EvidenceOut(CamelModel):
    id: uuid.UUID
    document_type: DocumentType
    title: str
    issuer: str
    certificate_number: str | None
    issue_date: date | None
    expiry_date: date | None
    visibility: Visibility
    file_name: str
    content_type: str
    size_bytes: int
    sha256: str
    review_status: Literal["SELF_DECLARED"] = Field(
        default="SELF_DECLARED", description="Uploading never means the document was checked with its issuer"
    )
    first_published_version: int | None
    created_at: datetime
