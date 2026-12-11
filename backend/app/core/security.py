"""Password hashing (Argon2id) and session tokens (HS256 JWT in an HttpOnly cookie, ADR-007)."""

import logging
import secrets
import uuid
from datetime import UTC, datetime, timedelta
from functools import lru_cache

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

from app.core.config import get_settings

log = logging.getLogger(__name__)
_hasher = PasswordHasher()  # argon2-cffi defaults to Argon2id with RFC 9106 low-memory parameters
_DUMMY_HASH = _hasher.hash(secrets.token_urlsafe(16))  # equalises timing for unknown emails


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password_hash: str | None, password: str) -> bool:
    try:
        return _hasher.verify(password_hash or _DUMMY_HASH, password) and password_hash is not None
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


@lru_cache
def jwt_secret() -> str:
    s = get_settings()
    if len(s.jwt_secret) >= 32:
        return s.jwt_secret
    if s.app_env in ("development", "test"):
        log.warning("JWT_SECRET missing or too short: using an ephemeral secret (sessions end on restart)")
        return secrets.token_urlsafe(48)
    raise RuntimeError("JWT_SECRET must be set (>= 32 chars) outside development")


def create_session_token(user_id: uuid.UUID) -> str:
    now = datetime.now(UTC)
    claims = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(minutes=get_settings().session_ttl_minutes),
        "jti": uuid.uuid4().hex,
    }
    return jwt.encode(claims, jwt_secret(), algorithm="HS256")


def decode_session_token(token: str) -> uuid.UUID | None:
    try:
        claims = jwt.decode(token, jwt_secret(), algorithms=["HS256"], options={"require": ["sub", "exp"]})
        return uuid.UUID(claims["sub"])
    except (jwt.PyJWTError, ValueError):
        return None
