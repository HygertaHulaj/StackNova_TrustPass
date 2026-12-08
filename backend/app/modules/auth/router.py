from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import ApiError
from app.core.security import create_session_token, verify_password
from app.core.throttle import LoginThrottle
from app.database.models import Membership, Organization, User
from app.database.session import get_db
from app.modules.audit.service import record
from app.modules.auth.schemas import LoginRequest, MembershipOut, MeOut
from app.modules.organizations.deps import current_user

router = APIRouter(prefix="/auth", tags=["auth"])
_s = get_settings()
throttle = LoginThrottle(_s.login_max_failures, _s.login_window_seconds)


def _me(db: Session, user: User) -> MeOut:
    rows = db.execute(
        select(Membership, Organization)
        .join(Organization, Organization.id == Membership.organization_id)
        .where(Membership.user_id == user.id, Membership.status == "ACTIVE", Organization.is_active.is_(True))
        .order_by(Organization.name)
    ).all()
    return MeOut(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        memberships=[
            MembershipOut(
                organization_id=o.id, organization_name=o.name, organization_identifier=o.public_identifier, role=m.role
            )
            for m, o in rows
        ],
    )


@router.post("/login", response_model=MeOut, responses={401: {}, 429: {}})
def login(body: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)) -> MeOut:
    email = body.email.strip().lower()
    key = f"{request.client.host if request.client else '?'}|{email}"
    if throttle.blocked(key):
        raise ApiError(429, "Too many failed sign-in attempts. Try again later.", "", "login_throttled")
    user = db.scalar(select(User).where(func.lower(User.email) == email))
    if not verify_password(user.password_hash if user else None, body.password) or user is None or not user.is_active:
        throttle.fail(key)
        raise ApiError(401, "Invalid email or password", "", "invalid_credentials")
    throttle.reset(key)
    s = get_settings()
    response.set_cookie(
        s.session_cookie_name,
        create_session_token(user.id),
        max_age=s.session_ttl_minutes * 60,
        httponly=True,
        secure=s.cookie_secure,
        samesite="strict",
        path="/api",
    )
    record(db, request, "auth.login", "user", str(user.id), user.id, None)
    db.commit()
    return _me(db, user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response) -> Response:
    s = get_settings()
    response.delete_cookie(s.session_cookie_name, path="/api", httponly=True, secure=s.cookie_secure, samesite="strict")
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.get("/me", response_model=MeOut, responses={401: {}})
def me(user: User = Depends(current_user), db: Session = Depends(get_db)) -> MeOut:
    return _me(db, user)
