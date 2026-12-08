"""Authentication + tenant context. Every private endpoint depends on `current_member` (or `require_role`),
and every private query filters by `ctx.organization_id` (docs/security/TENANT_ISOLATION.md)."""

import uuid
from collections.abc import Callable
from dataclasses import dataclass

from fastapi import Depends, Header, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import ApiError
from app.core.security import decode_session_token
from app.database.models import Membership, Organization, User
from app.database.session import get_db

WRITE_ROLES = ("OWNER", "EDITOR", "PUBLISHER")
PUBLISH_ROLES = ("OWNER", "PUBLISHER")


def _unauthenticated() -> ApiError:
    return ApiError(401, "Authentication required", "", "unauthenticated")


def current_user(request: Request, db: Session = Depends(get_db)) -> User:
    token = request.cookies.get(get_settings().session_cookie_name)
    user_id = decode_session_token(token) if token else None
    if user_id is None:
        raise _unauthenticated()
    user = db.get(User, user_id)
    if user is None or not user.is_active:  # disabled accounts lose access immediately
        raise _unauthenticated()
    return user


@dataclass(frozen=True)
class MemberContext:
    user: User
    organization: Organization
    role: str

    @property
    def organization_id(self) -> uuid.UUID:
        return self.organization.id


def current_member(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
    x_organization_id: uuid.UUID | None = Header(default=None),
) -> MemberContext:
    stmt = (
        select(Membership, Organization)
        .join(Organization, Organization.id == Membership.organization_id)
        .where(Membership.user_id == user.id, Membership.status == "ACTIVE", Organization.is_active.is_(True))
    )
    if x_organization_id is not None:
        stmt = stmt.where(Organization.id == x_organization_id)
    rows = db.execute(stmt).all()
    if not rows:
        raise ApiError(403, "No active organization membership", "", "no_membership")
    if len(rows) > 1:
        raise ApiError(400, "Select an organization with the X-Organization-Id header", "", "organization_required")
    membership, org = rows[0]
    return MemberContext(user=user, organization=org, role=membership.role)


def require_role(*roles: str) -> Callable[[MemberContext], MemberContext]:
    def dep(ctx: MemberContext = Depends(current_member)) -> MemberContext:
        if ctx.role not in roles:
            raise ApiError(
                403, "Your role does not allow this action", f"Requires one of {', '.join(roles)}", "forbidden_role"
            )
        return ctx

    return dep
