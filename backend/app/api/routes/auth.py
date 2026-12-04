"""Authentication endpoints: registration, login, profile and password flows."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import jwt
from fastapi import APIRouter, HTTPException, Request, status
from sqlalchemy import select

from app.api.deps import CurrentUser, DbSession, get_user_by_email
from app.api.serializers import serialize_user
from app.core.config import settings
from app.core.logging import get_logger
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.models import User, UserProfile
from app.schemas.auth import (
    ForgotPasswordRequest,
    MessageResponse,
    PasswordChangeRequest,
    ProfileUpdate,
    ResetPasswordRequest,
    UserCreate,
    UserLogin,
    UserPublic,
    UserWithToken,
)
from app.services import audit_service

router = APIRouter(prefix="/auth", tags=["Authentication"])
logger = get_logger(__name__)

RESET_TOKEN_MINUTES = 30
RESET_TOKEN_PURPOSE = "password_reset"


def _client_ip(request: Request) -> str | None:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else None


@router.post(
    "/register",
    response_model=UserWithToken,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new account",
)
def register(payload: UserCreate, db: DbSession, request: Request) -> UserWithToken:
    email = payload.email.lower().strip()
    if get_user_by_email(db, email):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists.",
        )

    user = User(
        email=email,
        hashed_password=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        role="user",
        is_active=True,
    )
    user.profile = UserProfile()
    db.add(user)
    db.commit()
    db.refresh(user)

    audit_service.record(
        db, action="auth.register", user=user, resource="user", resource_id=user.id,
        ip_address=_client_ip(request), user_agent=request.headers.get("user-agent"),
    )

    token = create_access_token(user.id, user.role)
    return UserWithToken(
        access_token=token,
        expires_in=settings.access_token_expire_minutes * 60,
        user=serialize_user(user),
    )


@router.post("/login", response_model=UserWithToken, summary="Obtain a JWT access token")
def login(payload: UserLogin, db: DbSession, request: Request) -> UserWithToken:
    user = get_user_by_email(db, payload.email.lower().strip())

    # Uniform error message: never reveal whether the email exists.
    if user is None or not verify_password(payload.password, user.hashed_password):
        audit_service.record(
            db, action="auth.login_failed", resource="user",
            detail={"email": payload.email.lower().strip()},
            ip_address=_client_ip(request), user_agent=request.headers.get("user-agent"),
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account has been deactivated. Please contact an administrator.",
        )

    user.last_login_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(user)

    audit_service.record(
        db, action="auth.login", user=user, resource="user", resource_id=user.id,
        ip_address=_client_ip(request), user_agent=request.headers.get("user-agent"),
    )

    token = create_access_token(user.id, user.role)
    return UserWithToken(
        access_token=token,
        expires_in=settings.access_token_expire_minutes * 60,
        user=serialize_user(user),
    )


@router.get("/me", response_model=UserPublic, summary="Current authenticated user")
def me(current_user: CurrentUser) -> UserPublic:
    return serialize_user(current_user)


@router.patch("/profile", response_model=UserPublic, summary="Update the current user's profile")
def update_profile(payload: ProfileUpdate, current_user: CurrentUser, db: DbSession) -> UserPublic:
    if payload.full_name:
        current_user.full_name = payload.full_name.strip()

    profile = current_user.profile
    if profile is None:
        profile = UserProfile(user_id=current_user.id)
        db.add(profile)

    for field in ("phone", "city", "bio", "avatar_url"):
        value = getattr(payload, field)
        if value is not None:
            setattr(profile, field, value.strip() if isinstance(value, str) else value)

    db.commit()
    db.refresh(current_user)
    return serialize_user(current_user)


@router.post("/change-password", response_model=MessageResponse, summary="Change the current password")
def change_password(
    payload: PasswordChangeRequest, current_user: CurrentUser, db: DbSession, request: Request
) -> MessageResponse:
    if not verify_password(payload.current_password, current_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The current password is incorrect.",
        )
    if payload.current_password == payload.new_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The new password must be different from the current password.",
        )

    current_user.hashed_password = hash_password(payload.new_password)
    db.commit()
    audit_service.record(
        db, action="auth.password_changed", user=current_user, resource="user",
        resource_id=current_user.id, ip_address=_client_ip(request),
    )
    return MessageResponse(message="Password updated successfully.")


@router.post("/forgot-password", summary="Request a password-reset token")
def forgot_password(payload: ForgotPasswordRequest, db: DbSession, request: Request) -> dict:
    """Start the password-reset workflow.

    NOTE - email delivery is intentionally not configured in this build. In
    development the reset token is returned directly so the flow is testable
    end-to-end. In production the token is omitted from the response and must
    be delivered by an email provider (configure ``SENDGRID_API_KEY`` etc.).
    """
    user = get_user_by_email(db, payload.email.lower().strip())
    audit_service.record(
        db, action="auth.forgot_password_requested", resource="user",
        detail={"email": payload.email.lower().strip()},
        ip_address=_client_ip(request),
    )

    response: dict = {
        "message": "If an account exists for that email address, reset instructions have been issued."
    }
    if user is None:
        # Do not leak account existence.
        return response

    reset_token = create_access_token(
        user.id,
        user.role,
        expires_delta=timedelta(minutes=RESET_TOKEN_MINUTES),
        extra_claims={"purpose": RESET_TOKEN_PURPOSE},
    )

    if settings.is_production:
        logger.warning(
            "Password reset requested for %s. Configure an email provider to deliver "
            "the reset token (see docs/deployment.md).",
            user.email,
        )
    else:
        response["reset_token"] = reset_token
        response["expires_in_minutes"] = RESET_TOKEN_MINUTES
        response["note"] = (
            "Development mode: the reset token is returned here because no email "
            "provider is configured. This field is never returned in production."
        )
    return response


@router.post("/reset-password", response_model=MessageResponse, summary="Complete a password reset")
def reset_password(payload: ResetPasswordRequest, db: DbSession, request: Request) -> MessageResponse:
    try:
        claims = decode_access_token(payload.reset_token)
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The reset link has expired. Please request a new one.",
        ) from None
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid reset token."
        ) from None

    if claims.get("purpose") != RESET_TOKEN_PURPOSE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid reset token."
        )

    user = db.get(User, int(claims["sub"]))
    if user is None or user.email != payload.email.lower().strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid reset token."
        )

    user.hashed_password = hash_password(payload.new_password)
    db.commit()
    audit_service.record(
        db, action="auth.password_reset", user=user, resource="user",
        resource_id=user.id, ip_address=_client_ip(request),
    )
    return MessageResponse(message="Password reset successfully. You can now log in.")


@router.post("/logout", response_model=MessageResponse, summary="Log out (client-side token discard)")
def logout(current_user: CurrentUser, db: DbSession) -> MessageResponse:
    """JWTs are stateless: the client discards the token. We record the event."""
    audit_service.record(db, action="auth.logout", user=current_user, resource="user",
                         resource_id=current_user.id)
    return MessageResponse(message="Logged out.")
