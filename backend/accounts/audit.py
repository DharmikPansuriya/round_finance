from __future__ import annotations

from typing import Any, Dict, Optional

from django.contrib.auth import get_user_model

from .models import AuditLog

User = get_user_model()


def record_audit_event(
    user: Optional[User],
    action: str,
    context: Optional[Dict[str, Any]] = None,
) -> AuditLog:
    """
    Persist an immutable audit record for key actions (link, sync, etc.).
    """
    payload = context or {}
    return AuditLog.objects.create(user=user, action=action, context=payload)

