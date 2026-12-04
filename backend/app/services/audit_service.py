"""Audit-trail helper.

Every privileged or state-changing action is recorded so the admin area can
show what happened, when and by whom.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.models import AuditLog, User

logger = get_logger(__name__)


def record(
    db: Session,
    *,
    action: str,
    user: User | None = None,
    resource: str | None = None,
    resource_id: str | int | None = None,
    detail: dict | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
    commit: bool = True,
) -> AuditLog | None:
    """Persist an audit-log row. Never raises into the request path."""
    try:
        entry = AuditLog(
            user_id=user.id if user else None,
            action=action,
            resource=resource,
            resource_id=str(resource_id) if resource_id is not None else None,
            detail=detail or {},
            ip_address=ip_address,
            user_agent=(user_agent or "")[:255] or None,
        )
        db.add(entry)
        if commit:
            db.commit()
        logger.info(
            "audit | action=%s | user=%s | resource=%s:%s",
            action,
            user.email if user else "anonymous",
            resource,
            resource_id,
        )
        return entry
    except Exception as exc:  # noqa: BLE001 - auditing must never break a request
        db.rollback()
        logger.warning("Failed to write audit log for action=%s: %s", action, exc)
        return None
