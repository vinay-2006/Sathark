# =============================================================================
# api.endpoints.notifications — Notification endpoints
# =============================================================================
# Notifications are system-generated — these endpoints only support reading
# and marking as read.
#
# Endpoints:
#   GET  /notifications/              — list own notifications (paginated)
#   PUT  /notifications/{id}/read     — mark a single notification as read
#   PUT  /notifications/read-all      — mark all own notifications as read
# =============================================================================

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from models.user import User
from schemas.common import APIResponse, ok
from schemas.notification import NotificationListResponse, NotificationResponse
from services.notification_service import NotificationService, get_notification_service
from utils.dependencies import get_current_user, get_db

router = APIRouter()


# ---------------------------------------------------------------------------
# Dependency wiring
# ---------------------------------------------------------------------------

def _get_service(db: AsyncSession = Depends(get_db)) -> NotificationService:
    return get_notification_service(db)


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.get(
    "/",
    response_model=APIResponse[NotificationListResponse],
    status_code=status.HTTP_200_OK,
    summary="List own notifications",
    description=(
        "Returns paginated in-app notifications for the authenticated user, "
        "newest first.  Also returns ``unread_count`` for badge rendering."
    ),
)
async def list_notifications(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    service: NotificationService = Depends(_get_service),
) -> APIResponse[NotificationListResponse]:
    """Retrieve paginated notifications for the current user."""
    result = await service.list_for_user(current_user.id, skip=skip, limit=limit)
    return ok("Notifications retrieved.", result)


@router.put(
    "/{notification_id}/read",
    response_model=APIResponse[NotificationResponse],
    status_code=status.HTTP_200_OK,
    summary="Mark a notification as read",
    description="Marks a single notification as read. Returns the updated notification.",
)
async def mark_notification_read(
    notification_id: UUID,
    current_user: User = Depends(get_current_user),
    service: NotificationService = Depends(_get_service),
) -> APIResponse[NotificationResponse]:
    """Mark a notification as read."""
    notification = await service.mark_read(notification_id, current_user.id)
    return ok("Notification marked as read.", NotificationResponse.model_validate(notification))


@router.put(
    "/read-all",
    response_model=APIResponse[dict],
    status_code=status.HTTP_200_OK,
    summary="Mark all notifications as read",
    description="Marks every unread notification for the current user as read.",
)
async def mark_all_notifications_read(
    current_user: User = Depends(get_current_user),
    service: NotificationService = Depends(_get_service),
) -> APIResponse[dict]:
    """Mark all unread notifications as read."""
    updated_count = await service.mark_all_read(current_user.id)
    return ok(
        f"{updated_count} notification(s) marked as read.",
        {"updated_count": updated_count},
    )
