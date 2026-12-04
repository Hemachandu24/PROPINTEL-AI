"""Response serialisers shared across routers."""

from __future__ import annotations

from app.models import User
from app.schemas.auth import UserPublic


def serialize_user(user: User) -> UserPublic:
    """Build a safe user payload (never includes the password hash)."""
    profile = user.profile
    return UserPublic(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=user.role,
        is_active=user.is_active,
        created_at=user.created_at,
        last_login_at=user.last_login_at,
        phone=getattr(profile, "phone", None),
        city=getattr(profile, "city", None),
        bio=getattr(profile, "bio", None),
        avatar_url=getattr(profile, "avatar_url", None),
    )
