"""Password hashing (Argon2) and JWT access tokens (PyJWT).

Security decisions
------------------
* Passwords are hashed with **Argon2id** (``argon2-cffi``), the current
  OWASP-recommended default. Plain-text passwords are never stored or logged.
* Access tokens are short-lived HS256 JWTs signed with ``JWT_SECRET_KEY``.
  Tokens carry only the subject id and role - no secrets.
* The secret key lives in the environment; it is never sent to the frontend.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError

from app.core.config import settings

_hasher = PasswordHasher()

#: JWT signing algorithm (configurable via ``JWT_ALGORITHM``).
ALGORITHM = settings.jwt_algorithm


def hash_password(password: str) -> str:
    """Hash a plain-text password with Argon2id."""
    return _hasher.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    """Constant-time verification of a password against its Argon2 hash."""
    try:
        return _hasher.verify(hashed_password, password)
    except (VerifyMismatchError, InvalidHashError):
        return False


def needs_rehash(hashed_password: str) -> bool:
    """True when the hash was created with outdated Argon2 parameters."""
    try:
        return _hasher.check_needs_rehash(hashed_password)
    except InvalidHashError:
        return True


def create_access_token(
    subject: str | int,
    role: str,
    expires_delta: timedelta | None = None,
    extra_claims: dict[str, Any] | None = None,
) -> str:
    """Create a signed JWT access token."""
    now = datetime.now(timezone.utc)
    expire = now + (expires_delta or timedelta(minutes=settings.access_token_expire_minutes))
    payload: dict[str, Any] = {
        "sub": str(subject),
        "role": role,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
        "iss": settings.app_name,
    }
    if extra_claims:
        payload.update(extra_claims)
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=ALGORITHM)


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode and validate a JWT. Raises ``jwt.PyJWTError`` when invalid."""
    return jwt.decode(
        token,
        settings.jwt_secret_key,
        algorithms=[ALGORITHM],
        issuer=settings.app_name,
    )
