import uuid
from typing import Any

from fastapi import Request
from sqlalchemy.orm import Session

from app.database.models import AuditLog

_FORBIDDEN_KEYS = {"password", "password_hash", "token", "jwt", "private_key", "secret"}


def record(
    db: Session,
    request: Request | None,
    action: str,
    resource_type: str,
    resource_id: str | None,
    actor_user_id: uuid.UUID | None,
    organization_id: uuid.UUID | None,
    details: dict[str, Any] | None = None,
) -> None:
    """Adds an audit row to the caller's transaction. Secret-looking keys are dropped defensively."""
    clean = {k: v for k, v in (details or {}).items() if k.lower() not in _FORBIDDEN_KEYS}
    db.add(
        AuditLog(
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            actor_user_id=actor_user_id,
            organization_id=organization_id,
            details=clean,
            request_id=getattr(request.state, "request_id", None) if request else None,
        )
    )
