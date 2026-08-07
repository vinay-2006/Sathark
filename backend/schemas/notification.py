# =============================================================================
# schemas.notification — Notification transport schemas
# =============================================================================

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from models.notification import NotificationType


# ---------------------------------------------------------------------------
# Response
# ---------------------------------------------------------------------------
class NotificationResponse(BaseModel):
    """Public representation of a notification returned by the API."""

    id: UUID
    user_id: UUID
    title: str
    message: str
    type: str
    is_read: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Update
# ---------------------------------------------------------------------------
class NotificationMarkRead(BaseModel):
    """Payload to mark a notification as read."""

    is_read: bool = Field(True, description="Set to true to mark as read.")


# ---------------------------------------------------------------------------
# List
# ---------------------------------------------------------------------------
class NotificationListResponse(BaseModel):
    """Paginated notification list with unread count."""

    items: list[NotificationResponse]
    total: int
    unread_count: int
