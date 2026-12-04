"""Admin-area and system-health schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class AdminUserOut(BaseModel):
    """Admin view of a user account (no password material)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str
    role: str
    is_active: bool
    created_at: datetime
    last_login_at: datetime | None = None


class UserAdminUpdate(BaseModel):
    role: str | None = Field(default=None, pattern="^(admin|user)$")
    is_active: bool | None = None


class HealthStatus(BaseModel):
    status: str
    app: str
    version: str
    environment: str
    database: str
    database_engine: str
    model_available: bool
    model_version: int | None = None
    timestamp: datetime
